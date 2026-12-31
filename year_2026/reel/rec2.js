const {chromium}=require('playwright');const {spawn}=require('child_process');
(async()=>{const [,,out,preview]=process.argv;
 const b=await chromium.launch({args:['--use-gl=swiftshader','--ignore-gpu-blocklist']});
 const p=await b.newPage({viewport:{width:1080,height:1920}});const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto('http://localhost:8766/reel2.html');const total=await p.evaluate(()=>window.ready);await p.evaluate(()=>document.fonts.ready);
 const frames=preview?preview.split(',').map(Number):[...Array(total).keys()];
 let ff=null;if(!preview)ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-c:v','libx264','-preset','slow','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',out],{stdio:['pipe','inherit','inherit']});
 const t0=Date.now();
 for(let i=0;i<(preview?Math.max(...frames)+1:total);i++){await p.evaluate(f=>window.renderAt(f),i);
  if(preview&&!frames.includes(i))continue;
  const buf=await p.screenshot({type:'jpeg',quality:92});
  if(preview)require('fs').writeFileSync(`${out}_${i}.jpg`,buf);else{if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r))}
  if(i%150===0)console.log(i,'/',total,((Date.now()-t0)/1000).toFixed(0)+'s')}
 if(ff){ff.stdin.end();await new Promise(r=>ff.on('close',r))}
 console.log('errs',errs.slice(0,3));await b.close()})();
