const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox'] });
  const p = await b.newPage();
  p.on('pageerror', e => console.log('ERR', e.message.slice(0, 100)));
  await p.goto('http://127.0.0.1:8899/share.html#r=z7ZlfUxNLFsC_Suq82iTTM5k_mbfd-3Bfb9W-bFUqdStCBDQmSIhoqVVEBYwEDMKKGhQUr8tuICaCJpCAVXhv-T3W6Znkia-wnu7JEBQUlK27t7xVFNPN9Jxz-vSvzzndXIHoRTBB9suaXwICF8GkBFJggv14DgicxpeSrLGNdSrb87eoYc_94pMMU8HRl8CE89F4DAicBxPOXQICQ2BCCgj0xMGU_JJKoGeYtxQCPWkuvvsCmBKBAdSMI_Hb7r7oIBDoxc-j6aEkEEgNtyVcoLylERi8AGaQQOoCmAqB0zKOjseTw2hqD5iQTMQvA4HhS2Am0vE4gdP9YF7h1rmvLoEZppTISoTAkCI6KpEjBFLnwAwDmy_biw0g0BqdZJnXQKC5_pTVCqxU_GCrtTlh1R5iO0KgD0wqEehBDZRyw2QFTO0agTNgnonGUzECAykww2GVaBES1kmQ_6bYMQhVIyRMNaJHIgQuycEOy1IDYIavoLGUEhhMDrelEEOSCADhs-O_JAI_AtEMWSggVDpgxN-BaHooErlGuFBZ2ROK5hz80Y9ADEVyTT1Msa6H3Fl8bkTkWoTAGT4rqpFg5BqBXm-NBgbR8VbtAZu85WObD9lq3oe9F6M-trTS3C4jDLFoKpn4-aJyqqd_MNY91I8d_VRv7Gz654vyqaH-aLIviU1cpNqDDyg5Gb5gtVV2N8cyd1ijAgTs1SVWus8XOAx2eR0IsPkFXO3xaYiQcISEgS2t4MhbtyFCJL9GoC-WHuxPDfV3A7kC9vwywqgIBaKFIkzJbwgxpuTXCRduUpz26TiYYYmEcZW7B3ibSthGZ8iyIpzPW4qEP1QmVCIyMQwiEaoYVCftHYqf9SFv9ss8Og0fBM6_3QDiTucvQOBvQFRiEJ3A-5HbzRfr9r3x9yMTbLLKJjNWbcQur7duLL8fydlvXrSKJWtj4f3IJApYn7NfP0N56XMaqmKlLb4lSltA4Fz610zC89cPQk0QycBNYM-vWBtZVplgpa3dRo43nrHKYzGalbbYxpsPKs6kExQltzIzKBkfBHreLiY9wZ79SKX8yQyszdxOtbn9yp1AdqT5JNfKzIg57FRbmZlm9YWnt7n9unVjeadqrxVQTzLNp2XP1rjvZmtA4PJvk-mPnRck-gHOs2rZnao96_qu-SRnl9e53utWfcqeXbfqU9bm5m4D_86NwfdbOEHx0U6Vjb5mpRtA4Gw0HeRuKCxzNxSW0ZJ3s58aYhDjkFXcqbYKy64byqi8VXhp1SY8TxSWWeWxkIYDC_9GvZfTKl_Yp1wvPpCel573_-p5n__AT1T9z_Sij80vOJU6Wndv3P0oKhCxy8KXZe7Ld3cTvZ_OQSXqoXOwyzUxh9Y_qm3TBUtOpc4qj1FatSLgGe5P9ArzS1nBZRYIdFLpwaMR7YD1u7FTZaURV9-j-bY-Vsqy0kM7-6a5tdWBbJaVMkAgKYh1prdRJz4InH2XT7hB4yNiP50pn6YzlRVqneltZ3p-t5FztqecqWzbBNHbbeR-kg10uDOVdRbWhHzxDpNjNCGjKdYG3_v4IBB_u_zx6rkeby2sse0JMaHdxq0fZMXXWljbbTzi_SwPjm86tkc86e76sTL37hjG3dO_Fj9d0oP9215Sq57zsGSLo4esKntxl41hXDndn-ilQu-K0Ivht-e3yeOi5OllhYL94LpTeOIt8NiKtxfYWHH_XuxJt_WXxgVV495mPBpVHlOsMtG6ftvTijFw3KWpMmpnRzp2oFOc4DgVJ_garnys7NCp7lSd4oRQZ23d8fgpTtirTz14xRBvYaMDGmDKjfOiIiGqO_tlXgT2Xuy3O0M8kRkKgWEwwyFkGjOURhQqUhauCIYDnl2TYIaDBN8MgulOYADTUyweOx9LcGGhD9PoTl6MDUZ7Y7z8G4qmhmJCDYGBvmQihqkV-0ECF9LReP_QZd5VCaT6ogN8rI5lUHTQfRWiBHr6o_FY9xAX2TPAK8rupKgv46KyuEaAl3Q8ne3lnj4wwxFetoWB5XPo-cZ1fIFSFD_VCPR0e60U6tMIxNKYubmNbGPNqt9kG2tYRJyS_FTzuX8aXbY2n9kFDFanJL9k-FhjhN1Zsmdfs_L2buMWyxd9XdFAVzLQFdtt4H5n926z_CRbnbMai2x7rvlmHrBOSCW4Nl3SieTXdYqFSFAhEAxKihJU0OZn_7IXGwFrcxMfomoNNNef4sPJvMKHPVLnj_lNp3Ff1K_NbKmZLQGhvGnVNlmlcjUYYJWKXV5v3n1wVQ60ClUnU7Rq5atY4hsBWQlQNaDQgB5QjIAiAS8iXYhamRmRRhEiryMg0kNtiOQgQmTsY8jJFA9iSPzt5BjqREjvRMgIHQchXjrs5e19CDWu70dI8kshgZDbEgjR34shTSXoJ22PIeV3YEg_FKHCsigpOELtjovQMeKQgoerk4lD-xEKHh6G5OMwxEP_XuX0BYY0tc0Qb6XA1PxqcI-hNkJW_aaLkNRGyKqNsGc3nUJNRDf31VSdLZXbFCEzzVdV-9EvbONl8-bYdxOw7HJNlI0867U7Lm0ebAqhlOiEhvbFKzz6tVk7qXil749XoU7WtK9nTZTKXvF6AGv5XJs16lfceOW2Um1vuKzp__t4RaALr3p8bHSZ5SdbjXprYa355rHTGNkfypSOUPbtkcx5Xnee1zlczvO6Vdt0MsWrwUBracpe28Kbg9WHV6WAkym2ClX2YIXNTV9VOGKUBrQADQX0gKwFqLGPMGd6ey9leh1BmGYcOSV-ETHlyIiphyO2PyWqx0GMn0aOnhKDXkoMCsRkP95CtRFTj4gYYhLysX_OWLWp1vN7bHWO3VlsLbz6XrIlFupetvQ6gi5VO07V_nXZku5nSw0dOVd-Tcl-YK78uGSnXslOvZJd9quyBxcaedRkiXzpPqdQa12vs3yuWb5x9AzqspmfZGOjroQ7ObZU_m6SK1Zv3pHS67hw0uOUcl97pMQ48pVHyq-p5Q48Un4c_KhfN9p88lYKW6r-55nyYIqsjby4e0KKvI6gKHj0Gu3kzpTa5w4E31Ck8Qu3jguwL1RpkkeRZLSrtOBelNOMb0ihHWGK-kT5JQD7w5VfeNfHb_CQHq_j0qMemR5KlBOiR-2khx6OzrHyo7i03LtO_Cw6Cr98EHdavJUCM9hZ4KsCHYHKERKk6rNqt_flwvI23jaXNuz7M82nRZZ_7I5UfE59zINpt3Grqz_QlQ50vW2IUGWXZ9lS2f333B8NNac4sReovI6LGv0_CFQnFafw_viocUryK7Rd6iu0ne0o_TNOITyRa_8F', { waitUntil: 'networkidle2', timeout: 60000 });
  await new Promise(r => setTimeout(r, 2000));
  const out = await p.evaluate(() => {
    const R = window.REPORT;
    let res = { has: !!R, av: null, sp: null, rel: null };
    try {
      const c = R.unpack(location.hash);
      res.av = c.av;
      res.sp = (c.band && c.band.sp) ? c.band.sp.slice(0, 2) : null;
    } catch (e) { res.rel = 'unpack:' + e.message; }
    const d = [...document.querySelectorAll('details')].find(x => /拆分三轴/.test(x.textContent));
    res.html = d ? d.innerHTML.slice(0, 500) : null;
    return res;
  });
  console.log(JSON.stringify(out, null, 1).slice(0, 1800));
  await b.close();
})();
