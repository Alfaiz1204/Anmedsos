"""Alat bantu menyusun laporan dengan format yang disalin dari template."""
import copy
import re

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


class Penyusun:
    def __init__(self, dok):
        self.dok = dok
        P = dok.paragraphs
        # contoh format dari template (indeks paragraf diperiksa manual)
        self.proto = {'isi': P[4], 'h1': P[2], 'h2': P[3], 'h3': P[112],
                      'h4': P[114], 'cap_tabel': P[19], 'cap_gambar': P[111],
                      'butir': P[14]}
        self.tabel_proto = dok.tables[0]

    def _rpr_dasar(self, jenis):
        par = self.proto[jenis]
        for r in par.runs:
            if r.text.strip() and r._r.rPr is not None:
                rpr = copy.deepcopy(r._r.rPr)
                break
        else:
            rpr = OxmlElement('w:rPr')
        for tag in ('w:i', 'w:iCs', 'w:highlight'):
            for el in rpr.findall(qn(tag)):
                rpr.remove(el)
        if jenis == 'isi' or jenis == 'butir':
            for tag in ('w:b', 'w:bCs'):
                for el in rpr.findall(qn(tag)):
                    rpr.remove(el)
        return rpr

    @staticmethod
    def _set(rpr, tag, nilai=True):
        for el in rpr.findall(qn(tag)):
            rpr.remove(el)
        if nilai:
            el = OxmlElement(tag)
            el.set(qn('w:val'), '1')
            # urutan anak rPr diatur skema; sisipkan di depan agar tetap sah
            rpr.insert(0, el)

    def _runs(self, markup, rpr_dasar):
        """*miring*, **tebal**, [[sorot kuning]]."""
        hasil = []
        pola = re.compile(r'(\*\*.+?\*\*|\*.+?\*|\[\[.+?\]\])')
        for bagian in pola.split(markup):
            if not bagian:
                continue
            rpr = copy.deepcopy(rpr_dasar)
            teks = bagian
            if bagian.startswith('**'):
                teks = bagian[2:-2]
                self._set(rpr, 'w:bCs')
                self._set(rpr, 'w:b')
            elif bagian.startswith('[['):
                teks = bagian[2:-2]
                hl = OxmlElement('w:highlight')
                hl.set(qn('w:val'), 'yellow')
                rpr.append(hl)
            elif bagian.startswith('*'):
                teks = bagian[1:-1]
                self._set(rpr, 'w:iCs')
                self._set(rpr, 'w:i')
            r = OxmlElement('w:r')
            r.append(rpr)
            t = OxmlElement('w:t')
            t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            t.text = teks
            r.append(t)
            hasil.append(r)
        return hasil

    def par(self, jenis, markup='', halaman_baru=False, jc=None, ind=None):
        p = self.dok.add_paragraph()
        el = p._p
        for anak in list(el):
            el.remove(anak)
        ppr = copy.deepcopy(self.proto[jenis]._p.pPr)
        if jenis == 'butir':
            for np_ in ppr.findall(qn('w:numPr')):
                ppr.remove(np_)
        if halaman_baru:
            pb = OxmlElement('w:pageBreakBefore')
            pb.set(qn('w:val'), '1')
            # pageBreakBefore harus sebelum spacing/ind/jc menurut skema
            ref = ppr.find(qn('w:spacing'))
            if ref is None:
                ref = ppr.find(qn('w:ind'))
            if ref is not None:
                ref.addprevious(pb)
            else:
                ppr.append(pb)
        if jc:
            for x in ppr.findall(qn('w:jc')):
                ppr.remove(x)
            j = OxmlElement('w:jc')
            j.set(qn('w:val'), jc)
            rpr_par = ppr.find(qn('w:rPr'))
            if rpr_par is not None:
                rpr_par.addprevious(j)
            else:
                ppr.append(j)
        if ind:
            lama = ppr.find(qn('w:ind'))
            baru = OxmlElement('w:ind')
            for k, v in ind.items():
                baru.set(qn('w:' + k), str(v))
            if lama is not None:
                lama.addprevious(baru)
                ppr.remove(lama)
            else:
                ppr.append(baru)
        el.append(ppr)
        for r in self._runs(markup, self._rpr_dasar(jenis)):
            el.append(r)
        return p

    def isi(self, markup):
        return self.par('isi', markup)

    def butir(self, nomor, markup):
        """Butir bernomor manual dengan inden gantung (tanpa numbering otomatis)."""
        return self.par('butir', '%s\t%s' % (nomor, markup),
                        ind={'left': 720, 'hanging': 360, 'right': 4})

    def ganti(self, paragraf, markup):
        """Ganti isi paragraf template, pertahankan pPr dan format dasar run."""
        el = paragraf._p
        rpr = None
        for r in paragraf.runs:
            if r.text.strip() and r._r.rPr is not None:
                rpr = copy.deepcopy(r._r.rPr)
                break
        if rpr is None:
            rpr = OxmlElement('w:rPr')
        for tag in ('w:i', 'w:iCs'):
            for x in rpr.findall(qn(tag)):
                rpr.remove(x)
        for r in el.findall(qn('w:r')):
            el.remove(r)
        for r in self._runs(markup, rpr):
            el.append(r)

    def gambar(self, jalur, lebar_cm, keterangan):
        p = self.dok.add_paragraph()
        ppr = copy.deepcopy(self.proto['cap_gambar']._p.pPr)
        for x in ppr.findall(qn('w:rPr')):
            ppr.remove(x)
        kn = OxmlElement('w:keepNext')
        kn.set(qn('w:val'), '1')
        ppr.insert(0, kn)
        p._p.insert(0, ppr)
        p.add_run().add_picture(str(jalur), width=Cm(lebar_cm))
        self.par('cap_gambar', keterangan)

    def tabel(self, keterangan, kepala, baris, lebar_cm, rata=None):
        self.par('cap_tabel', keterangan)
        n = len(kepala)
        rata = rata or ['left'] * n
        tw = [int(round(c / 2.54 * 1440)) for c in lebar_cm]
        t = self.dok.add_table(rows=len(baris) + 1, cols=n)
        tbl = t._tbl
        tblpr = copy.deepcopy(self.tabel_proto._tbl.tblPr)
        tblpr.find(qn('w:tblW')).set(qn('w:w'), str(sum(tw)))
        tbl.remove(tbl.tblPr)
        tbl.insert(0, tblpr)
        grid = tbl.find(qn('w:tblGrid'))
        for g, w in zip(grid.findall(qn('w:gridCol')), tw):
            g.set(qn('w:w'), str(w))
        sel_proto = self.tabel_proto.rows[0].cells[0]._tc
        batas = copy.deepcopy(sel_proto.tcPr.find(qn('w:tcBorders')))
        ppr_proto = sel_proto.find(qn('w:p')).pPr
        rpr_kepala = copy.deepcopy(self.tabel_proto.rows[0].cells[0].paragraphs[0].runs[0]._r.rPr)
        rpr_isi = copy.deepcopy(self.tabel_proto.rows[1].cells[0].paragraphs[0].runs[0]._r.rPr)
        semua = [kepala] + baris
        for i, (tr, nilai) in enumerate(zip(t.rows, semua)):
            if i == 0:
                trpr = tr._tr.get_or_add_trPr()
                th = OxmlElement('w:tblHeader')
                th.set(qn('w:val'), '1')
                trpr.append(th)
            for j, (sel, isi) in enumerate(zip(tr.cells, nilai)):
                tc = sel._tc
                tcpr = tc.get_or_add_tcPr()
                for x in list(tcpr):
                    tcpr.remove(x)
                tcw = OxmlElement('w:tcW')
                tcw.set(qn('w:w'), str(tw[j]))
                tcw.set(qn('w:type'), 'dxa')
                tcpr.append(tcw)
                tcpr.append(copy.deepcopy(batas))
                p = tc.find(qn('w:p'))
                for x in list(p):
                    p.remove(x)
                ppr = copy.deepcopy(ppr_proto)
                for x in ppr.findall(qn('w:jc')):
                    ppr.remove(x)
                jc = OxmlElement('w:jc')
                jc.set(qn('w:val'), 'center' if i == 0 else rata[j])
                rp = ppr.find(qn('w:rPr'))
                if rp is not None:
                    rp.addprevious(jc)
                else:
                    ppr.append(jc)
                p.append(ppr)
                for r in self._runs(str(isi), rpr_kepala if i == 0 else rpr_isi):
                    p.append(r)
        # paragraf kosong sesudah tabel, supaya teks berikut tidak menempel
        self.par('isi', '')
        return t
