import fs from 'node:fs';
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
  fs.writeFileSync('README.md',readme);
  fs.writeFileSync('profile.json',JSON.stringify(config,null,2)+'\n');
}
