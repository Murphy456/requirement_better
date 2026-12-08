(() => {
  const toggle=document.getElementById('presentation-toggle');
  if(!toggle)return;
  const slides=[...document.querySelectorAll('article .lesson-section[data-time]:not([data-time=""])')];
  const previous=document.getElementById('previous'), next=document.getElementById('next');
  const navigation=document.getElementById('slide-navigation'), counter=document.getElementById('page-count');
  let enabled=false,index=0;
  function show(focus=false){
    slides.forEach((slide,i)=>{slide.hidden=enabled&&i!==index;});
    previous.disabled=index===0;next.disabled=index===slides.length-1;
    counter.textContent=`${index+1} / ${slides.length}`;
    if(enabled&&focus){slides[index]?.focus();window.scrollTo(0,0);}
  }
  toggle.addEventListener('click',()=>{
    enabled=!enabled;document.body.classList.toggle('presenting',enabled);
    toggle.setAttribute('aria-pressed',String(enabled));toggle.textContent=enabled?'返回全文阅读':'分段投屏';
    navigation.hidden=!enabled;show(enabled);
  });
  function move(delta){index=Math.max(0,Math.min(slides.length-1,index+delta));show(true);}
  previous.addEventListener('click',()=>move(-1));next.addEventListener('click',()=>move(1));
  document.addEventListener('keydown',event=>{
    if(!enabled||event.ctrlKey||event.altKey||event.metaKey||event.target.closest('input,textarea,select,[contenteditable]'))return;
    if(event.key==='ArrowRight'||event.key==='PageDown'){event.preventDefault();move(1);}
    if(event.key==='ArrowLeft'||event.key==='PageUp'){event.preventDefault();move(-1);}
    if(event.key==='Escape')toggle.click();
  });
  show();
})();
