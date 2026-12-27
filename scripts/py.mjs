// lance un script Python avec l'interpréteur présent : python3, python ou py, sous Windows comme ailleurs. MAISON_PYTHON en impose un.
import {spawnSync} from 'node:child_process';
const essais=[process.env.MAISON_PYTHON&&[process.env.MAISON_PYTHON],['python3'],['python'],['py','-3']].filter(Boolean);
const choix=essais.find(([p,...a])=>{const r=spawnSync(p,[...a,'-c','import sys;print(sys.version_info[0])'],{encoding:'utf8'});return r.status===0&&r.stdout.trim()==='3'});
if(!choix){console.error('Python 3 est introuvable : l’installer, ou donner son chemin dans MAISON_PYTHON.');process.exit(1)}
const r=spawnSync(choix[0],[...choix.slice(1),...process.argv.slice(2)],{stdio:'inherit',env:{...process.env,PYTHONUTF8:'1'}});
process.exit(r.status??1);
