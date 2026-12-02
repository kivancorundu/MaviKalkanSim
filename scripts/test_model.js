// index.html içindeki JS çıkarım kodunu (MODEL-BASLA..MODEL-BITIS) olduğu gibi yükler ve Python tahminleriyle karşılaştırır.
// Çalıştırma: node scripts/test_model.js
const fs = require('fs'), path = require('path');
const kok = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(kok, 'index.html'), 'utf8');
const m = html.match(/\/\*MODEL-BASLA\*\/([\s\S]*?)\/\*MODEL-BITIS\*\//);
if (!m) throw new Error('Model bloğu index.html içinde yok');
const { modelRisk, secModel, aucHesapla } = new Function(m[1] + '; return { modelRisk, secModel, aucHesapla };')();
const model = JSON.parse(fs.readFileSync(path.join(kok, 'data/model.json'), 'utf8'));
const rp = JSON.parse(fs.readFileSync(path.join(kok, 'data/replay.json'), 'utf8'));
const bek = JSON.parse(fs.readFileSync(path.join(kok, 'data/test_beklenen.json'), 'utf8'));
const gomulu = JSON.parse(html.match(/id="v-model">([\s\S]*?)<\/script>/)[1].replace(/<\\\//g, '</'));
if (JSON.stringify(gomulu) !== JSON.stringify(model)) throw new Error('index.html içindeki model, data/model.json ile aynı değil');
const T = rp.tarihler, B = rp.bolgeler.marmara, OZ = model.ozellikler;
let n = 0, maxFark = 0, gozlenen = 0;
for (const h of Object.keys(bek)) {
  for (const [anahtar, beklenen] of Object.entries(bek[h])) {
    const [t, la, lo] = anahtar.split('|'); const d = T.indexOf(t); const c = B.hucre.findIndex((x) => String(x[0]) === la && String(x[1]) === lo);
    if (d < 0 || c < 0) throw new Error('anahtar bulunamadı ' + anahtar);
    const x = OZ.map((o) => B.oz[o][d - Number(h)][c]);
    const p = modelRisk(secModel(model, Number(h), Number(t.slice(5, 7))), x, null);
    if (p === null) throw new Error('JS null döndürdü: ' + anahtar);
    const f = Math.abs(p - beklenen); maxFark = Math.max(maxFark, f); n++; if (B.goz[d][c] === 1) gozlenen++;
    if (f > 1e-6) throw new Error(`Fark büyük: ${h} ${anahtar} js=${p} py=${beklenen}`);
  }
}
// AUC: Python'un hesabıyla (data/model_metrikleri.json, ufuk 0) aynı olmalı
const s = [], y = [];
for (let d = 0; d < T.length; d++) for (let c = 0; c < B.hucre.length; c++) if (B.goz[d][c] === 1) {
  const x = OZ.map((o) => B.oz[o][d][c]); const p = modelRisk(secModel(model, 0, Number(T[d].slice(5, 7))), x, null);
  if (p !== null) { s.push(p); y.push(B.km2[d][c] >= 0.5 ? 1 : 0); }
}
const auc = aucHesapla(s, y); const met = JSON.parse(fs.readFileSync(path.join(kok, 'data/model_metrikleri.json'), 'utf8')).ufuklar['0'].roc_auc;
if (Math.abs(auc - met) > 1e-9) throw new Error(`AUC farkı: js=${auc} py=${met}`);
console.log(`TAMAM: ${n} satır (${gozlenen} uydu-gözlenmiş, 4 ufuk), en büyük mutlak fark ${maxFark.toExponential(2)} < 1e-6; JS AUC ${auc.toFixed(6)} = Python ${met.toFixed(6)}`);
