(function(){var ss=(document.body.dataset.states||'').split(' ');var s=new URLSearchParams(location.search).get('s');if(ss.indexOf(s)<0)s=ss[0];
document.querySelectorAll('[data-s]').forEach(function(e){e.classList.toggle('s-off',e.dataset.s.split(' ').indexOf(s)<0)});document.body.dataset.state=s})();
