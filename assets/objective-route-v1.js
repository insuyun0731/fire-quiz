(()=>{"use strict";const u=new URL(location.href);const q=u.searchParams;
if(q.get("review")==="1"||(!q.has("archive")&&!q.has("round")&&!q.has("date")&&!q.has("auth")&&!u.hash)){
 const next=new URL("objective.html",u);location.replace(next);
}
})();
