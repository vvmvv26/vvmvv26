import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {renderAssets,renderREADME,palette,icons} from './expressive-render.mjs';
const config=JSON.parse(fs.readFileSync('profile.json','utf8'));
config.palettes={light:palette(config.seed,config.scheme,false),dark:palette(config.seed,config.scheme,true)};
const data=JSON.parse(fs.readFileSync('public-data.json','utf8'));
const avatar='data:image/jpeg;base64,'+fs.readFileSync('avatar.jpg').toString('base64');
const preview=process.argv.includes('--preview');
const renderConfig=preview?{...config,motion:false,hero:{...config.hero,typing:false}}:config;
const assets=renderAssets(renderConfig,data,icons,avatar);
// All hidden cards are discarded, and no pinned repositories are injected.
const allowed=/^assets\/(hero|about|stack|stats|wave|credit|button(?:-\d+|-l|-r)?)-(light|dark)\.svg$/;
for(const k of Object.keys(assets)) if(!allowed.test(k))delete assets[k];
const dir=preview?'preview':'assets';
fs.mkdirSync(dir,{recursive:true});
for(const [k,v] of Object.entries(assets))fs.writeFileSync(dir+'/'+k.split('/')[1],v);
if(!preview){
  const activityUrl=config.buttons.items.find(item => item.icon === 'monitoring')?.url?.replaceAll('&', '&amp;');
  let readme=renderREADME(config,data,assets);
  // GitHub renders SVGs as images; attach links in README, not inside SVG.
  if(activityUrl) readme=readme.replace(/<picture><source media="\(prefers-color-scheme: dark\)" srcset="assets\/stats-dark\.svg"><img src="assets\/stats-light\.svg" width="100%" alt="[^"]*"><\/picture>/,card=>'<a href="'+activityUrl+'">'+card+'</a>');
  // Use content-versioned filenames so GitHub's image cache never shows old stats.
  const hash=createHash('sha256').update(assets['assets/stats-light.svg']).update(assets['assets/stats-dark.svg']).digest('hex').slice(0,12);
  for(const theme of ['light','dark']){
    const old='stats-'+theme+'.svg', next='stats-'+hash+'-'+theme+'.svg';
    fs.renameSync('assets/'+old,'assets/'+next);
    readme=readme.replaceAll('assets/'+old,'assets/'+next);
  }
  for(const name of fs.readdirSync('assets')){
    if(/^stats-[a-f0-9]{12}-(light|dark)\.svg$/.test(name) && !name.startsWith('stats-'+hash+'-'))fs.unlinkSync('assets/'+name);
  }
  fs.writeFileSync('README.md',readme);
  fs.writeFileSync('profile.json',JSON.stringify(config,null,2)+'\n');
}
