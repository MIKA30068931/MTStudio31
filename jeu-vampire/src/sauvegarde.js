// Sauvegarde locale, dans le navigateur du joueur. Tout fonctionne aussi quand le stockage est refusé.
const CLE = 'glencairn.partie', SON = 'glencairn.muet';

const lire = (cle) => { try { return localStorage.getItem(cle); } catch { return null; } };
const ecrire = (cle, v) => { try { localStorage.setItem(cle, v); return true; } catch { return false; } };

export const sauvegarde = {
  lire(defis) {
    try {
      const p = JSON.parse(lire(CLE));
      if (!p || p.v !== 1 || !Array.isArray(p.sceaux)) return null;
      const nombre = (x, defaut, min, max) => (Number.isFinite(x) ? Math.min(max, Math.max(min, x)) : defaut);
      return {
        sceaux: p.sceaux.filter((s) => defis.includes(s)),
        sang: nombre(p.sang, 100, 40, 100), temps: nombre(p.temps, 0, 0, 1e7),
        proies: nombre(p.proies, 0, 0, 1e6), chutes: nombre(p.chutes, 0, 0, 1e6), foretVue: !!p.foretVue, vues: Array.isArray(p.vues) ? p.vues.filter((v) => typeof v === 'string').slice(0, 40) : [],
        x: nombre(p.x, 0, -112, 112), z: nombre(p.z, 15, -119, 105), y: nombre(p.y, 0, -20, 20), angle: nombre(p.angle, Math.PI, -10, 10),
      };
    } catch { return null; }
  },
  ecrire(J) {
    const { sang, temps, proies, chutes, foretVue, angle, vues, sol: [x, z, y = 0] } = J;
    return ecrire(CLE, JSON.stringify({ v: 1, sceaux: [...J.sceaux], sang, temps, proies, chutes, foretVue, vues: [...(vues || [])], angle, x, z, y }));
  },
  effacer() { try { localStorage.removeItem(CLE); } catch { /* rien à effacer */ } },
  get muet() { return lire(SON) === '1'; },
  set muet(oui) { ecrire(SON, oui ? '1' : '0'); },
};

// Les marques du Livre des Défis, gardées à part de la partie en cours.
const MARQUES = 'glencairn.marques';
export const marques = {
  lire(connus) { try { return new Set(JSON.parse(lire(MARQUES)).filter((m) => connus.includes(m))); } catch { return new Set(); } },
  ecrire: (m) => ecrire(MARQUES, JSON.stringify([...m])),
};
