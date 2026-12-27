// Validateur officiel Khronos. npm install, puis : node scripts/valide_gltf.cjs
let v;try{v=require('gltf-validator')}catch{process.exit(3)}
const fs=require('fs'),path=require('path'),R=path.join(__dirname,'..','exports');
(async()=>{let e=0;for(const f of fs.readdirSync(R).filter(f=>/^house.*\.glb$/.test(f)).sort()){
  // tangentes calculées à l'affichage et coordonnées de texture inutilisées : sans conséquence
  const r=await v.validateBytes(new Uint8Array(fs.readFileSync(path.join(R,f))),{maxIssues:0,ignoredIssues:['MESH_PRIMITIVE_GENERATED_TANGENT_SPACE','UNUSED_OBJECT']}),i=r.info;
  e+=r.issues.numErrors;console.log(`${f} : ${r.issues.numErrors} erreur, ${r.issues.numWarnings} avertissement, ${i.totalTriangleCount} triangles, ${i.drawCallCount} lots`)}
process.exit(e?1:0)})()
