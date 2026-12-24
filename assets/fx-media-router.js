/* One OS media session for the active native player only. */
(function(){
  "use strict";
  var ms=navigator.mediaSession, configs=new Map(), current=null, external=false, serial=0, lastPaint=0;
  var actions=["play","pause","stop","seekto","seekbackward","seekforward","previoustrack","nexttrack"];
  function set(n,fn){if(ms)try{ms.setActionHandler(n,fn);}catch(e){}}
  function active(a){return !external&&current===a;}
  function seek(a,t){if(!active(a)||!Number.isFinite(t))return;var d=a.duration;try{a.currentTime=Math.max(0,Number.isFinite(d)&&d>0?Math.min(d,t):t);}catch(e){}paint(a,true);}
  function paint(a,force){
    if(!ms||!active(a))return;
    var now=Date.now();if(!force&&now-lastPaint<750)return;lastPaint=now;
    try{ms.playbackState=!a.paused&&!a.ended?"playing":"paused";}catch(e){}
    try{var d=a.duration;if(Number.isFinite(d)&&d>0)ms.setPositionState({duration:d,playbackRate:a.playbackRate>0?a.playbackRate:1,position:Math.min(d,Math.max(0,a.currentTime||0))});else ms.setPositionState();}catch(e){}
  }
  function metadata(a){if(!ms||!active(a)||!window.MediaMetadata)return;var cfg=configs.get(a);try{var m=cfg&&cfg.metadata&&cfg.metadata();if(m)ms.metadata=new MediaMetadata(m);}catch(e){}}
  function play(a){if(!a||!configs.has(a))return;claim(a);var token=serial;try{if(a.ended)a.currentTime=0;var p=a.play();if(p&&p.catch)p.catch(function(e){if(token===serial&&active(a)){paint(a,true);var c=configs.get(a);if(e&&e.name!=="AbortError"&&c&&c.error)c.error();}});}catch(e){if(active(a))paint(a,true);}}
  function pause(a){if(!active(a))return;serial++;try{a.pause();}catch(e){}paint(a,true);}
  function bind(a){
    var c=configs.get(a)||{};
    function on(n,fn){set(n,function(d){if(active(a))fn(d||{});});}
    on("play",function(){play(a);});on("pause",function(){pause(a);});on("stop",function(){pause(a);});
    on("seekto",function(d){seek(a,d.seekTime);});
    on("seekbackward",function(d){seek(a,(a.currentTime||0)-(d.seekOffset||15));});
    on("seekforward",function(d){seek(a,(a.currentTime||0)+(d.seekOffset||15));});
    on("previoustrack",function(){if(c.step)c.step(-1);else seek(a,(a.currentTime||0)-15);});
    on("nexttrack",function(){if(c.step)c.step(1);else seek(a,(a.currentTime||0)+15);});
  }
  function claim(a){if(!configs.has(a))return;var changed=current!==a||external;external=false;current=a;if(changed){serial++;lastPaint=0;configs.forEach(function(_c,b){if(b!==a&&!b.paused){try{b.pause();}catch(e){}}});}bind(a);metadata(a);paint(a,true);}
  function register(a,c){if(!a||configs.has(a))return;configs.set(a,c||{});a.addEventListener("play",function(){claim(a);});["playing","pause","ended","loadedmetadata","durationchange","seeked","ratechange","error"].forEach(function(n){a.addEventListener(n,function(){paint(a,true);});});a.addEventListener("timeupdate",function(){paint(a,false);});}
  function relinquish(){external=true;current=null;serial++;configs.forEach(function(_c,a){try{if(!a.paused)a.pause();}catch(e){}});actions.forEach(function(n){set(n,null);});if(ms)try{ms.metadata=null;ms.playbackState="none";ms.setPositionState();}catch(e){}}
  window.FXMediaRouter={register:register,claim:claim,active:active,paint:paint,play:play,pause:pause,external:relinquish,metadata:metadata,current:function(){return current;}};
})();
