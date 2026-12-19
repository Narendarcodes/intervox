(function(){var ss=[].slice.call(document.querySelectorAll('.switch a')).map(function(a){return a.dataset.k});var s=new URLSearchParams(location.search).get('s');if(ss.indexOf(s)<0)s=ss[0];
document.querySelectorAll('[data-s]').forEach(function(e){e.classList.toggle('s-off',e.dataset.s.split(' ').indexOf(s)<0)});
document.querySelectorAll('.switch a').forEach(function(a){a.href='?s='+a.dataset.k;if(a.dataset.k===s)a.classList.add('on')});document.body.dataset.state=s})();
