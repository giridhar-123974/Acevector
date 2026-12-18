"use strict";
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let token = localStorage.getItem("pf_token") || "";
let user = JSON.parse(localStorage.getItem("pf_user") || "null");
let view = "home";
let searchTerm = "";
if(localStorage.getItem("pf_theme")==="dark") document.body.classList.add("dark");

function toast(msg){ const t=$("toast"); t.textContent=msg; t.classList.add("show");
  clearTimeout(t._x); t._x=setTimeout(()=>t.classList.remove("show"),3400); }
async function api(path, opts={}){
  const res = await fetch(path, {method: opts.method||"GET",
    headers: {"Content-Type":"application/json", ...(token?{Authorization:"Bearer "+token}:{})},
    body: opts.body ? JSON.stringify(opts.body) : undefined});
  const data = await res.json().catch(()=>({}));
  if(!res.ok) throw Object.assign(new Error(data.error||("HTTP "+res.status)), {data, status:res.status});
  return data;
}

const ACCOUNTS = [
  ["employee","Employee","Giridhar Naik","giridhar@peopleflow.demo"],
  ["hr_admin","HR Administrator","Kavita Rao","kavita@peopleflow.demo"],
  ["hr_manager","‍HR Manager","Priya Sharma","priya@peopleflow.demo"],
  ["manager","‍Dept Manager","Rahul Mehta","rahul@peopleflow.demo"],
  ["it","IT Support","Amit Verma","amit@peopleflow.demo"],
  ["admin_staff","Admin Staff","Rohan Das","rohan@peopleflow.demo"],
  ["finance","Finance / Payroll","Neha Gupta","neha@peopleflow.demo"],
  ["super_admin","Super Admin","System Admin","admin@peopleflow.demo"],
  ["team_leader","Team Leader","Arjun Patil","arjun@peopleflow.demo"],
  ["ld_staff","L&D Staff","Sara Thomas","sara@peopleflow.demo"],
  ["senior_mgmt","Senior Mgmt","Vikram Rao","vikram@peopleflow.demo"]];
$("accounts").innerHTML = ACCOUNTS.map((a,i)=>
  `<button data-email="${a[3]}" class="${i===0?"sel":""}"><b>${a[1]}</b><span>${a[2]}</span></button>`).join("");
document.querySelectorAll("[data-email]").forEach(b=>b.onclick=()=>{
  document.querySelectorAll("[data-email]").forEach(x=>x.classList.toggle("sel",x===b));
  $("email").value=b.dataset.email; });

$("loginBtn").onclick = async ()=>{
  try{
    const d = await api("/api/auth/login",{method:"POST",body:{email:$("email").value,password:$("password").value}});
    token=d.token; user=d.user;
    localStorage.setItem("pf_token",token); localStorage.setItem("pf_user",JSON.stringify(user));
    enterApp(); toast("Welcome, "+user.name);
  }catch(e){ $("loginMsg").textContent = ""+e.message; }
};

function showHome(){ $("homeView").style.display="block"; $("loginView").style.display="none"; $("appView").hidden=true; window.scrollTo(0,0); }
function showLogin(create=false){ $("homeView").style.display="none"; $("loginView").style.display="flex";
  $("registerBox").hidden=!create; if(create) setTimeout(()=>$("regName").focus(),50); }
$("homeSignInBtn").onclick=()=>showLogin(false);
$("heroDemoBtn").onclick=()=>showLogin(false);
$("homeCreateBtn").onclick=()=>showLogin(true);
$("heroCreateBtn").onclick=()=>showLogin(true);
$("createSectionBtn").onclick=()=>showLogin(true);
$("backHomeBtn").onclick=showHome;
$("showRegisterBtn").onclick = ()=>{ $("registerBox").hidden=false;
  $("registerBox").scrollIntoView({behavior:"smooth",block:"center"}); $("regName").focus(); };
$("showLoginBtn").onclick = ()=>{ $("registerBox").hidden=true; $("email").focus(); };
$("registerBtn").onclick = async ()=>{
  try{
    const d = await api("/api/auth/register",{method:"POST",body:{
      name:$("regName").value, email:$("regEmail").value,
      department:$("regDept").value, password:$("regPassword").value}});
    token=d.token; user=d.user;
    localStorage.setItem("pf_token",token); localStorage.setItem("pf_user",JSON.stringify(user));
    enterApp(); toast("Account created. Welcome, "+user.name);
  }catch(e){ $("registerMsg").textContent = ""+e.message; }
};
$("logoutBtn").onclick = ()=>{ token=""; user=null; localStorage.clear();
  $("appView").hidden=true; $("loginView").style.display="none"; showHome(); };
$("bellBtn").onclick = async ()=>{ $("notifPanel").hidden=!$("notifPanel").hidden; loadNotifications(); };
$("themeBtn").onclick = ()=>{ document.body.classList.toggle("dark");
  localStorage.setItem("pf_theme", document.body.classList.contains("dark")?"dark":"light"); };
$("globalSearch").addEventListener("keydown", e=>{
  if(e.key==="Enter"){ searchTerm=e.target.value.trim().toLowerCase(); view="tickets"; enterApp(); }});
$("readAllBtn").onclick = async ()=>{ await api("/api/notifications/read-all",{method:"POST",body:{}}); loadNotifications(); };

const NAV = [
  ["Employee Operations", [["home","Home","⌂"],["tasks","Tasks",""],["tickets","Tickets",""],["approvals","Approvals",""],
    ["policies","Policies · AI RAG",""],["leave","Leave & Payroll",""]]],
  ["People & Lifecycle", [["onboarding","Onboarding",""],["employees","Employees",""],["dsar","DSAR",""]]],
  ["Platform", [["analytics","Analytics",""],["radar","AI ProblemRadar",""],["integrations","Integrations & Rules",""],["audit","Audit Log",""]]]];
const initials = name => name.split(" ").map(w=>w[0]).slice(0,2).join("").toUpperCase();
function enterApp(){
  $("homeView").style.display="none"; $("loginView").style.display="none"; $("appView").hidden=false;
  $("userName").textContent=user.name;
  $("userMeta").textContent=`${user.designation} · ${user.department} · ${user.employee_code}`;
  $("sideName").textContent=user.name;
  $("sideRole").textContent=user.designation+" · "+user.role.replace("_"," ");
  $("sideAvatar").textContent=initials(user.name);
  $("topAvatar").textContent=initials(user.name);
  $("nav").innerHTML = NAV.map(g=>`<div class="nav-group">${g[0]}</div>` +
    g[1].map(n=>`<button class="nav-btn ${n[0]===view?"active":""}" data-view="${n[0]}"><span class="ico">${n[2]}</span>${n[1]}</button>`).join("")).join("");
  document.querySelectorAll(".nav-btn").forEach(b=>b.onclick=()=>{view=b.dataset.view; enterApp();});
  loadNotifications(); render();
}
async function loadNotifications(){
  try{ const d=await api("/api/notifications");
    const unread=d.notifications.filter(n=>!n.is_read).length;
    $("bellCount").textContent=unread?`(${unread})`:"";
    $("notifList").innerHTML=d.notifications.length?d.notifications.map(n=>
      `<div class="notif-item">${n.is_read?"":""}${esc(n.text)}</div>`).join("")
      :'<p class="muted small">No notifications.</p>';
  }catch(e){}
}
const badge = s => `<span class="badge ${["Resolved","Approved","Assigned"].includes(s)?"ok":s.includes("Review")||s.includes("Pending")?"warn":s==="Rejected"?"bad":""}">${esc(s)}</span>`;
const ticketHtml = t => `<div class="ticket pri-${esc(t.priority)}"><div class="row between"><div><b>${t.code}</b>
  <span class="badge dept">${esc(t.department)}</span> <span class="badge ${t.priority==="High"?"bad":t.priority==="Low"?"":"warn"}">${esc(t.priority)} priority</span> ${badge(t.status)}
  ${t.human_review?'<span class="badge warn">Human Review</span>':""}</div>
  <span class="tiny muted">due ${new Date(t.due_at).toLocaleString()}</span></div>
  <div class="ticket-title">${esc(t.title)}</div>
  <div class="meta"><span>${esc(t.requester||"")}</span><span>${esc(t.category)}</span>
  <span>‍${esc(t.assignee||"")}</span><span>AI ${Math.round((t.confidence||0)*100)}% (${esc(t.ai_source||"")})</span></div>
  ${user.role!=="employee"?`<div class="row" style="margin-top:10px"><label class="small">Status
    <select data-status="${t.id}">${["Submitted","Under Review","Needs Human Review","Pending Approval","Assigned","In Progress","Waiting for Employee","Resolved","Closed","Rejected"]
      .map(s=>`<option ${s===t.status?"selected":""}>${s}</option>`).join("")}</select></label>
    <button class="btn secondary small" data-escalate="${t.id}">Escalate</button></div>`:""}
  </div>`;
function bindTickets(){
  document.querySelectorAll("[data-status]").forEach(s=>s.onchange=async()=>{
    await api("/api/tickets/"+s.dataset.status,{method:"PATCH",body:{status:s.value}});
    toast("Ticket updated → "+s.value); render(); loadNotifications(); });
  document.querySelectorAll("[data-escalate]").forEach(b=>b.onclick=async()=>{
    await api(`/api/tickets/${b.dataset.escalate}/escalate`,{method:"POST",body:{}});
    toast("Escalated to manager"); render(); });
}

async function render(){
  const c=$("content"); c.innerHTML='<p class="muted">Loading from backend…</p>';
  try{ await VIEWS[view](c); }catch(e){ c.innerHTML=`<div class="card">${esc(e.message)}</div>`; }
}
const VIEWS = {
async home(c){
  const [a,t] = await Promise.all([api("/api/analytics"), api("/api/tickets")]);
  const hour = new Date().getHours();
  const greet = hour<12?"Good morning":hour<17?"Good afternoon":"Good evening";
  const maxDept = Math.max(1, ...a.by_department.map(x=>x.count));
  c.innerHTML = `<div class="hero-banner">
    <h1>${greet}, ${esc(user.name.split(" ")[0])} </h1>
    <p>Describe any problem in normal language. PeopleFlow AI routes it to the right department,
    applies company rules, and tracks it to resolution — no follow-up emails needed.</p>
    <div class="hero-chips"><span>AI routing</span><span>Approval workflows</span>
      <span>Grounded policy answers</span><span>Full audit trail</span></div></div>
  <div class="ask"><label class="small muted"><b>SMART REQUEST</b></label>
    <textarea id="ask" rows="2" placeholder="e.g. I need a new laptop for my new project…"></textarea>
    <div class="row between"><span class="tiny muted">AI recommends — rules decide. AI never approves sensitive actions.</span>
    <button class="btn" id="submitBtn">Submit request →</button></div>
    <div>${["I need a new laptop for my new project","I cannot access my company email","I need my payslip",
      "I want to apply for leave","I need access to GitHub","Urgent: VPN is down and I cannot work"]
      .map(e=>`<button class="chip" data-ex="${esc(e)}">${esc(e)}</button>`).join("")}</div>
    <div id="askResult"></div></div>
  <div class="grid c4">
    ${[["","blue","Total requests",a.total_requests],["","teal","Open requests",a.open],
       ["⏳","amber","Pending approvals",a.pending_approvals],["","red","Overdue (SLA)",a.overdue]]
      .map(s=>`<div class="card stat-card"><div class="stat-ico ${s[1]}">${s[0]}</div>
        <div><div class="stat">${s[3]}</div><div class="stat-label">${s[2]}</div></div></div>`).join("")}
  </div>
  <div class="card"><h2>Quick actions</h2><div class="quick">
    ${[["","Apply for Leave","Balance-checked, manager approval","I want to apply for 2 days annual leave"],
       ["","Request Payslip","Routed to Finance / Payroll","I need my payslip for this month"],
       ["","Report IT Problem","Hardware, access, software","I cannot access my company email"],
       ["","Request Document","Experience / relieving letter","I need an experience letter"],
       ["","Software Access","Approval-gated provisioning","I need access to GitHub"],
       ["","Facilities Issue","Admin & office support","Office maintenance issue at my desk"]]
      .map(q=>`<button data-ex="${esc(q[3])}"><span class="q-ico">${q[0]}</span>${q[1]}<span>${q[2]}</span></button>`).join("")}
  </div></div>
  <div class="grid c2">
    <div class="card"><h2>Department workload</h2>
      ${a.by_department.map(x=>`<div class="small" style="margin:10px 0"><b>${esc(x.department)}</b>
        <span class="muted">— ${x.count} requests</span>
        <div class="bar"><i style="width:${100*x.count/maxDept}%"></i></div></div>`).join("")||'<p class="muted">No data yet.</p>'}
    </div>
    <div class="card"><h2>60-second demo flow</h2>
      <ol class="small" style="margin:0;padding-left:19px;line-height:1.9">
        <li>Submit <i>“I need a new laptop”</i> above → AI routes to IT, approval created.</li>
        <li>Sign in as <b>Manager</b> → Approvals → Approve.</li>
        <li>Back as Employee → notification + ticket Assigned.</li>
        <li>Policies → ask about leaves → answer with source.</li>
      </ol></div>
  </div>
  <div class="card"><h2>Recent tickets (your role scope)</h2>
    ${t.tickets.slice(0,5).map(ticketHtml).join("")||'<p class="muted">No tickets yet.</p>'}</div>`;
  bindTickets();
  document.querySelectorAll("[data-ex]").forEach(b=>b.onclick=()=>{$("ask").value=b.dataset.ex;$("ask").focus();});
  $("submitBtn").onclick = async (force=false)=>{
    const message=$("ask").value.trim(); if(!message) return toast("Type your request first");
    try{
      const d=await api("/api/requests",{method:"POST",body:{message,force}});
      $("askResult").innerHTML=`<div class="notice good"><b>${d.ticket.code}</b> created →
        <b>${esc(d.ticket.department)}</b> / ${esc(d.ticket.category)} · ${badge(d.ticket.status)} ·
        AI confidence ${Math.round(d.classification.confidence*100)}% via ${esc(d.classification.source)}<br>
        <span class="small">${esc(d.classification.reason||"")}</span></div>`;
      toast(d.ticket.code+" created"); loadNotifications();
    }catch(e){
      if(e.status===409){ $("askResult").innerHTML=`<div class="notice warn">Similar open ticket
        <b>${esc(e.data.duplicate_of)}</b> already exists.
        <button class="btn small" id="forceBtn">Create anyway</button></div>`;
        $("forceBtn").onclick=()=>$("submitBtn").onclick(true);
      } else toast(""+e.message);
    }
  };
},
async tickets(c){
  const d=await api("/api/tickets");
  let filter="All";
  const draw=()=>{
    let list=d.tickets;
    if(filter==="Open") list=list.filter(t=>!["Resolved","Closed","Rejected"].includes(t.status));
    if(filter==="Pending Approval") list=list.filter(t=>t.status==="Pending Approval");
    if(filter==="Resolved") list=list.filter(t=>["Resolved","Closed"].includes(t.status));
    if(searchTerm) list=list.filter(t=>(t.code+" "+t.title+" "+(t.requester||"")+" "+t.department).toLowerCase().includes(searchTerm));
    $("ticketList").innerHTML=list.map(ticketHtml).join("")||
      '<div class="card empty"><span class="e-ico"></span>No tickets match. Submit a smart request from Home.</div>';
    document.querySelectorAll("[data-filter]").forEach(b=>b.classList.toggle("sel",b.dataset.filter===filter));
    bindTickets();
  };
  c.innerHTML=`<div class="page-head"><h1>Tickets</h1>
    <p>Every request, tracked to resolution. Server-side role scope — you only see tickets your role may access.
    ${searchTerm?`Showing results for “<b>${esc(searchTerm)}</b>”. <button class="chip" id="clearSearch">Clear search</button>`:""}</p></div>
    <div class="filters">${["All","Open","Pending Approval","Resolved"]
      .map(f=>`<button class="chip" data-filter="${f}">${f}</button>`).join("")}</div>
    <div id="ticketList"></div>`;
  document.querySelectorAll("[data-filter]").forEach(b=>b.onclick=()=>{filter=b.dataset.filter;draw();});
  const clear=$("clearSearch"); if(clear) clear.onclick=()=>{searchTerm="";$("globalSearch").value="";render();};
  draw();
},
async approvals(c){
  const d=await api("/api/approvals");
  c.innerHTML=`<div class="page-head"><h1>Approvals</h1><p>Workflow engine: approving assigns the ticket, notifies the employee and writes an audit entry.</p></div>`+
    (d.approvals.map(a=>`<div class="ticket"><div class="row between"><div><b>${a.code}</b>
      <span class="badge">${esc(a.department)}</span> ${badge(a.status)}</div></div>
      <div style="font-weight:600;margin-top:6px">${esc(a.title)}</div>
      <div class="meta"><span>${esc(a.requester)}</span><span>${esc(a.category)}</span></div>
      ${a.status==="Pending"&&["manager","hr_manager","super_admin"].includes(user.role)?
        `<div class="row" style="margin-top:10px"><button class="btn teal small" data-approve="${a.id}">Approve</button>
         <button class="btn danger small" data-reject="${a.id}">Reject</button></div>`:""}</div>`).join("")
      ||'<div class="card">No approvals.</div>');
  document.querySelectorAll("[data-approve],[data-reject]").forEach(b=>b.onclick=async()=>{
    const approve=b.hasAttribute("data-approve");
    await api(`/api/approvals/${approve?b.dataset.approve:b.dataset.reject}/decide`,
      {method:"POST",body:{approve,comment:approve?"Approved":"Rejected"}});
    toast(approve?"Approved — ticket assigned":"Rejected"); render(); loadNotifications(); });
},
async policies(c){
  const d=await api("/api/policies");
  c.innerHTML=`<div class="page-head"><h1>Company Policies · AI RAG</h1><p>Answers are retrieved from approved policy documents only, with the source shown.
  Unknown questions are refused, never invented.</p></div>
  <div class="ask"><textarea id="pq" rows="2" placeholder="How many annual leaves can I take?"></textarea>
    <div class="row between"><span class="tiny muted">TF-IDF vector retrieval + grounded answer (LLM if configured)</span>
    <button class="btn" id="askPolicy">Ask AI →</button></div>
    <div>${["How many annual leaves can I take?","When is salary credited?","How many days can I work from home?",
      "How fast are reimbursements paid?","What is the notice period?"]
      .map(q=>`<button class="chip" data-pq="${esc(q)}">${esc(q)}</button>`).join("")}</div>
    <div id="policyResult"></div></div>
  <div class="card"><h2>Approved documents in the knowledge base</h2>
    ${d.policies.map(p=>`<div class="kv"><div><b>${esc(p.title)} v${esc(p.version)}</b><span class="badge">${esc(p.category)}</span></div></div>`).join("")}</div>`;
  document.querySelectorAll("[data-pq]").forEach(b=>b.onclick=()=>{$("pq").value=b.dataset.pq;$("askPolicy").click();});
  $("askPolicy").onclick=async()=>{
    const d=await api("/api/policies/ask",{method:"POST",body:{question:$("pq").value}});
    $("policyResult").innerHTML=`<div class="notice ${d.source?"good":"warn"}">${esc(d.answer)}
      ${d.source?`<div class="small" style="margin-top:8px">Source: <b>${esc(d.source)}</b> ·
      retrieval score ${d.confidence} · ${esc(d.ai_source)}</div>`:""}</div>`; };
},
async onboarding(c){
  const d=await api("/api/onboarding");
  c.innerHTML=`<div class="page-head"><h1>Onboarding Automation</h1><p>HR adds a joiner — tasks for HR, IT, Admin, L&amp;D and Manager are generated automatically.</p></div>
  <div class="card"><h2>Add new joiner (HR)</h2><div class="row">
    <input id="obName" placeholder="Employee name" style="flex:1;min-width:160px">
    <select id="obDept"><option>Engineering</option><option>HR</option><option>IT</option><option>Finance</option><option>Product</option></select>
    <input type="date" id="obDate"><button class="btn" id="obBtn">Create + auto-generate tasks</button></div></div>`+
    d.onboarding.map(o=>`<div class="card"><div class="row between"><h2>${esc(o.name)} · ${esc(o.department)}</h2>
      <span class="badge ok">${o.progress}% complete</span></div>
      <div class="bar"><i style="width:${o.progress}%"></i></div>
      ${o.tasks.map(t=>`<label class="task-row">
        <input type="checkbox" data-task="${t.id}" ${t.done?"checked":""}>
        <span class="${t.done?"done-text":""}">${esc(t.label)}</span>
        <span class="badge">${esc(t.owner_department)}</span><span class="muted">${esc(t.owner)}</span></label>`).join("")}</div>`).join("");
  $("obDate").value=new Date(Date.now()+7*864e5).toISOString().slice(0,10);
  $("obBtn").onclick=async()=>{ try{
      const r=await api("/api/onboarding",{method:"POST",body:{name:$("obName").value,department:$("obDept").value,joining_date:$("obDate").value}});
      toast(`Onboarding created — ${r.tasks_created} tasks auto-assigned`); render();
    }catch(e){ toast(""+e.message+" (sign in as HR)"); } };
  document.querySelectorAll("[data-task]").forEach(x=>x.onchange=async()=>{
    await api("/api/onboarding/tasks/"+x.dataset.task,{method:"PATCH",body:{done:x.checked}}); render(); });
},
async leave(c){
  const d=await api("/api/leave/me");
  let payroll="";
  try{ const p=await api("/api/payroll/me");
    payroll=`<div class="kv"><div><b>Employee</b>${esc(p.employee)} (${esc(p.code)})</div>
      <div><b>Gross / Deductions / Net</b>₹${p.gross.toLocaleString()} / ₹${p.deductions.toLocaleString()} / ₹${p.net.toLocaleString()}</div>
      <div><b>Salary credit</b>${esc(p.salary_credit)}</div></div>
      <p class="tiny muted">Dummy payslip, synthetic data. Visible only to you and authorized Finance.</p>`;
  }catch(e){ payroll=`<p>${esc(e.message)} — server-side permission check working.</p>`; }
  c.innerHTML=`<div class="page-head"><h1>Leave &amp; Payroll</h1><p>Configurable rules, balance validation, manager approval — and payroll that stays private.</p></div><div class="grid c3">
    <div class="card"><div class="stat">${d.balances.annual}</div><div class="muted small">Annual leave days left (of 18)</div></div>
    <div class="card"><div class="stat">${d.balances.sick}</div><div class="muted small">Sick leave days left (of 12)</div></div>
    <div class="card"><h2>Holidays</h2>${d.holidays.map(h=>`<div class="small"><b>${h[0]}</b> — ${h[1]}</div>`).join("")}</div></div>
  <div class="grid c2"><div class="card"><h2>Apply for leave</h2>
    <div class="row"><label class="small">Days <input type="number" id="lvDays" value="2" min="1" style="width:80px"></label>
    <label class="small">From <input type="date" id="lvFrom"></label>
    <button class="btn teal" id="lvBtn">Apply (rule-checked)</button></div><div id="lvMsg"></div></div>
  <div class="card"><h2>Payroll & documents</h2>${payroll}
    <div class="row">${["I need my payslip for this month","I need an experience letter","I need my tax document Form 16"]
      .map(t=>`<button class="btn secondary small" data-doc="${esc(t)}">${esc(t.replace("I need ","Request "))}</button>`).join("")}</div></div></div>`;
  $("lvFrom").value=new Date(Date.now()+7*864e5).toISOString().slice(0,10);
  $("lvBtn").onclick=async()=>{ try{
      const r=await api("/api/leave",{method:"POST",body:{days:+$("lvDays").value,from:$("lvFrom").value,type:"annual"}});
      $("lvMsg").innerHTML=`<div class="notice good">${r.ticket.code} created — manager approval requested.</div>`;
      loadNotifications();
    }catch(e){ $("lvMsg").innerHTML=`<div class="notice warn">${esc(e.message)}</div>`; } };
  document.querySelectorAll("[data-doc]").forEach(b=>b.onclick=async()=>{
    const r=await api("/api/requests",{method:"POST",body:{message:b.dataset.doc,force:true}});
    toast(r.ticket.code+" → "+r.ticket.department); loadNotifications(); });
},
async dsar(c){
  const d=await api("/api/dsar");
  c.innerHTML=`<div class="page-head"><h1>DSAR · Personal Data Requests</h1><p>Identity verification + human review before any data release. Configurable 30-day deadline.</p></div>
  <div class="card"><div class="row"><select id="dsarType"><option>Access my personal data</option>
    <option>Correct my personal data</option><option>Export my personal data</option><option>Delete my personal data</option></select>
    <input id="dsarDetail" placeholder="Optional detail" style="flex:1;min-width:160px">
    <button class="btn" id="dsarBtn">Submit DSAR</button></div></div>`+
    d.dsars.map(x=>`<div class="ticket"><b>${x.reference}</b> ${badge(x.status)}
      <div style="font-weight:600;margin-top:6px">${esc(x.type)}</div>
      <div class="meta"><span>${esc(x.requester)}</span><span>Identity: ${esc(x.identity_status)}</span>
      <span>⏱ Due ${new Date(x.due_at).toLocaleDateString()}</span></div></div>`).join("");
  $("dsarBtn").onclick=async()=>{ const r=await api("/api/dsar",{method:"POST",
    body:{type:$("dsarType").value,detail:$("dsarDetail").value}});
    toast(r.reference+" registered — human review required"); render(); };
},
async employees(c){
  const d=await api("/api/employees");
  c.innerHTML=`<div class="page-head"><h1>Employees &amp; Roles</h1><p>Directory with role-based permissions enforced by the backend on every endpoint.</p></div><div class="card table-wrap"><table>
    <tr><th>Code</th><th>Name</th><th>Role</th><th>Department</th><th>Manager</th><th>Status</th></tr>
    ${d.employees.map(e=>`<tr><td>${e.employee_code}</td><td><div class="person"><div class="avatar">${initials(e.name)}</div>
      <div><b>${esc(e.name)}</b><div class="tiny muted">${esc(e.email)}</div></div></div></td>
      <td>${esc(e.designation)}</td><td>${esc(e.department)}</td><td>${esc(e.manager||"—")}</td><td>${badge(e.status)}</td></tr>`).join("")}
    </table></div>
  <div class="card"><h2>Add employee (HR)</h2><div class="row">
    <input id="empName" placeholder="Full name" style="flex:1;min-width:150px">
    <input id="empEmail" placeholder="work@email.com" style="flex:1;min-width:170px">
    <select id="empDept"><option>Engineering</option><option>HR</option><option>IT</option><option>Finance</option>
      <option>Admin</option><option>Learning and Development</option><option>Operations</option><option>Sales</option><option>Marketing</option></select>
    <input id="empTitle" placeholder="Job title" style="width:160px">
    <button class="btn" id="empBtn">Create employee</button></div>
    <p class="tiny muted">Creates a real login (password demo123) with leave balances. Then use Onboarding to auto-generate joining tasks.</p></div>`;
  $("empBtn").onclick=async()=>{ try{
      const r=await api("/api/employees",{method:"POST",body:{name:$("empName").value,email:$("empEmail").value,
        department:$("empDept").value,designation:$("empTitle").value||"Employee"}});
      toast("Employee created · "+r.employee_code); render();
    }catch(e){ toast(""+e.message+" (sign in as HR)"); } };
},
async analytics(c){
  const a=await api("/api/analytics");
  const max=Math.max(1,...a.by_department.map(x=>x.count));
  c.innerHTML=`<div class="page-head"><h1>Analytics</h1><p>Computed live from database records — no invented numbers.</p></div>
  <div class="grid c4">${[["","blue","Total requests",a.total_requests],["","teal","Open",a.open],
    ["","green","Resolved",a.resolved],["","red","Overdue",a.overdue],
    ["⏳","amber","Pending approvals",a.pending_approvals],["‍","violet","Human review",a.human_review],
    ["⭐","amber","Avg feedback",a.avg_feedback+" "],["","blue","Open DSARs",a.dsar_open],
    ["","teal","Tasks total",a.tasks_total],["","green","Tasks completed",a.tasks_completed],
    ["","red","Tasks blocked",a.tasks_blocked],["","violet","Active employees",a.employees_total]]
    .map(s=>`<div class="card stat-card"><div class="stat-ico ${s[1]}">${s[0]}</div>
      <div><div class="stat">${s[3]}</div><div class="stat-label">${s[2]}</div></div></div>`).join("")}</div>
  <div class="grid c2"><div class="card"><h2>Department workload</h2>
    ${a.by_department.map(x=>`<div class="small" style="margin:8px 0"><b>${esc(x.department)}</b> — ${x.count}
      <div class="bar"><i style="width:${100*x.count/max}%"></i></div></div>`).join("")}</div>
  <div class="card"><div class="row between"><h2>Reports</h2>
    <button class="btn secondary small" id="csvBtn">Download task report (CSV)</button></div>
    <p class="small muted">Generated live from database records.</p></div>
  <div class="card"><h2>Top categories</h2>${a.by_category.map(x=>
    `<div class="kv"><div><b>${esc(x.category)}</b>${x.count}</div></div>`).join("")}</div></div>`;
},
async _csvWire(){},
async integrations(c){
  const [d,r]=await Promise.all([api("/api/integrations"),api("/api/rules")]);
  c.innerHTML=`<div class="page-head"><h1>Integrations &amp; Business Rules</h1><p>PeopleFlow orchestrates your existing tools instead of replacing them.</p></div>
  <div class="card"><h2>Live configuration</h2><div class="kv">
    <div><b>LLM AI</b>${d.llm_configured?"Configured (live)":"Local fallback + RAG (set LLM_API_KEY to enable)"}</div>
    <div><b>Webhook</b>${d.webhook_configured?"Configured":"Not configured (mock dispatch logged)"}</div>
    <div><b>Email SMTP</b>${d.smtp_configured?"Configured":"Not configured (mock dispatch logged)"}</div></div></div>
  <div class="grid c2">${d.integrations.map(g=>`<div class="card"><div class="row between"><h3>${esc(g.name)}</h3>
    <span class="badge warn">ADAPTER</span></div><p class="small muted">${esc(g.description)}</p>
    <p class="small">${esc(g.status)}</p>
    <button class="btn secondary small" data-int="${esc(g.name)}">Test adapter</button></div>`).join("")}</div>
  <div class="card"><h2>Business rules engine</h2>
    ${r.rules.map(x=>`<label class="row small" style="padding:8px 0;border-bottom:1px solid var(--line)">
      <input type="checkbox" data-rule="${x.key}" ${x.enabled?"checked":""}> ${esc(x.label)}</label>`).join("")}
    <p class="tiny muted">Toggling needs HR Manager / Super Admin — enforced by the backend.</p></div>`;
  document.querySelectorAll("[data-int]").forEach(b=>b.onclick=async()=>{
    const r=await api("/api/integrations/"+encodeURIComponent(b.dataset.int)+"/test",{method:"POST",body:{}});
    toast(r.result); render(); });
  document.querySelectorAll("[data-rule]").forEach(x=>x.onchange=async()=>{ try{
      await api("/api/rules",{method:"PATCH",body:{key:x.dataset.rule,enabled:x.checked}});
      toast("Rule updated"); }catch(e){ toast(""+e.message); render(); } });
},
async tasks(c){
  const [d,emp,goals] = await Promise.all([api("/api/tasks"),api("/api/employees"),api("/api/goals")]);
  const canCreate=["hr_admin","hr_manager","manager","team_leader","super_admin"].includes(user.role);
  const canReview=["manager","team_leader","hr_manager","super_admin"].includes(user.role);
  const stat=(label,n)=>`<div class="card stat-card"><div><div class="stat">${n}</div><div class="stat-label">${label}</div></div></div>`;
  c.innerHTML=`<div class="page-head"><h1>Intelligent Task Management</h1>
    <p>HR and managers assign work, employees update progress and report blockers, managers review and approve — every action is saved in task history.</p></div>
  <div class="grid c4">${stat("Total tasks",d.tasks.length)}
    ${stat("In progress",d.tasks.filter(t=>t.status==="In Progress").length)}
    ${stat("Blocked",d.tasks.filter(t=>t.status==="Blocked").length)}
    ${stat("Awaiting review",d.tasks.filter(t=>t.status==="Submitted for Review").length)}</div>
  ${canCreate?`<div class="card"><h2>Create & assign task</h2>
    <div class="row"><input id="tkTitle" placeholder="Task title" style="flex:2;min-width:200px">
    <select id="tkAssignee">${emp.employees.map(e=>`<option value="${e.id}">${esc(e.name)} (${esc(e.department)})</option>`).join("")}</select>
    <select id="tkPriority"><option>Low</option><option selected>Medium</option><option>High</option><option>Critical</option></select>
    <input type="date" id="tkDue"><button class="btn" id="tkBtn">Assign task</button></div>
    <textarea id="tkDesc" rows="2" placeholder="Description / instructions" style="margin-top:10px"></textarea></div>`:""}
  <div id="taskList">${d.tasks.map(t=>`<div class="ticket pri-${t.priority==="Critical"||t.priority==="High"?"High":"Normal"}">
    <div class="row between"><div><b>${t.code}</b> <span class="badge dept">${esc(t.department)}</span>
      <span class="badge ${t.priority==="Critical"?"bad":t.priority==="High"?"warn":""}">${esc(t.priority)}</span> ${badge(t.status)}</div>
      <span class="tiny muted">due ${esc(t.due_date||"—")}</span></div>
    <div class="ticket-title">${esc(t.title)}</div>
    <p class="small muted">${esc(t.description||"")}</p>
    <div class="meta"><span>Assigned: <b>${esc(t.assignee)}</b></span><span>‍By: ${esc(t.assigner)}</span>
      <span>${t.progress}% complete</span>${t.blocker?`<span>Blocker: ${esc(t.blocker)}</span>`:""}</div>
    <div class="bar"><i style="width:${t.progress}%"></i></div>
    <div class="row" style="margin-top:12px">
      <label class="small">Progress <input type="number" min="0" max="100" value="${t.progress}" data-prog="${t.id}" style="width:76px">%</label>
      <input placeholder="Progress note / blocker" data-note="${t.id}" style="flex:1;min-width:160px">
      <button class="btn secondary small" data-update="${t.id}">Update</button>
      <button class="btn secondary small" data-block="${t.id}">Report blocker</button>
      <button class="btn teal small" data-submit="${t.id}">Submit for review</button>
      ${canReview?`<button class="btn small" data-tapprove="${t.id}">Approve</button>
      <button class="btn danger small" data-treject="${t.id}">Request changes</button>`:""}
      <button class="btn secondary small" data-history="${t.id}">History</button>
    </div><div id="hist-${t.id}"></div></div>`).join("")||'<div class="card empty"><span class="e-ico"></span>No tasks yet.</div>'}</div>
  <div class="card"><h2>Goals & performance</h2>
    ${goals.goals.map(g=>`<div class="kv"><div><b>${esc(g.title)}</b><span class="muted small"> · ${esc(g.owner)} · ${esc(g.category||"")}</span>
      <span>${g.progress}%</span></div></div><div class="bar"><i style="width:${g.progress}%"></i></div>`).join("")||'<p class="muted">No goals yet.</p>'}
    <div class="row" style="margin-top:12px"><input id="goalTitle" placeholder="New goal title" style="flex:1;min-width:180px">
    <button class="btn secondary small" id="goalBtn">Add goal</button></div></div>`;
  const due=$("tkDue"); if(due) due.value=new Date(Date.now()+7*864e5).toISOString().slice(0,10);
  const create=$("tkBtn"); if(create) create.onclick=async()=>{ try{
      const r=await api("/api/tasks",{method:"POST",body:{title:$("tkTitle").value,description:$("tkDesc").value,
        assignee_id:+$("tkAssignee").value,priority:$("tkPriority").value,due_date:$("tkDue").value}});
      toast(r.code+" assigned"); render(); loadNotifications();
    }catch(e){ toast(""+e.message); } };
  const note=id=>document.querySelector(`[data-note="${id}"]`).value;
  const prog=id=>+document.querySelector(`[data-prog="${id}"]`).value;
  document.querySelectorAll("[data-update]").forEach(b=>b.onclick=async()=>{ try{
      await api(`/api/tasks/${b.dataset.update}/updates`,{method:"POST",body:{progress:prog(b.dataset.update),note:note(b.dataset.update)}});
      toast("Progress saved"); render(); }catch(e){ toast(""+e.message); } });
  document.querySelectorAll("[data-block]").forEach(b=>b.onclick=async()=>{ try{
      await api(`/api/tasks/${b.dataset.block}/updates`,{method:"POST",body:{progress:prog(b.dataset.block),
        note:"Blocker reported",blocker:note(b.dataset.block)||"Blocked — needs manager help"}});
      toast("Blocker reported to manager"); render(); }catch(e){ toast(""+e.message); } });
  document.querySelectorAll("[data-submit]").forEach(b=>b.onclick=async()=>{ try{
      await api(`/api/tasks/${b.dataset.submit}/submit`,{method:"POST",body:{note:note(b.dataset.submit)}});
      toast("Submitted for review"); render(); }catch(e){ toast(""+e.message); } });
  document.querySelectorAll("[data-tapprove],[data-treject]").forEach(b=>b.onclick=async()=>{
    const approve=b.hasAttribute("data-tapprove"); const id=approve?b.dataset.tapprove:b.dataset.treject;
    try{ await api(`/api/tasks/${id}/${approve?"approve":"reject"}`,{method:"POST",body:{comment:note(id)}});
      toast(approve?"Task approved & completed":"Changes requested"); render(); loadNotifications();
    }catch(e){ toast(""+e.message); } });
  document.querySelectorAll("[data-history]").forEach(b=>b.onclick=async()=>{
    const d2=await api("/api/tasks/"+b.dataset.history);
    $("hist-"+b.dataset.history).innerHTML=`<div class="notice">${d2.updates.map(u=>
      `<div class="small" style="padding:6px 0;border-bottom:1px solid var(--line)"><b>${esc(u.actor)}</b> —
       ${esc(u.prev_status||"—")} → <b>${esc(u.new_status||"")}</b> · ${u.progress??""}% · ${esc(u.note||"")}
       <div class="tiny muted">${new Date(u.created_at).toLocaleString()}</div></div>`).join("")}</div>`; });
  $("goalBtn").onclick=async()=>{ if(!$("goalTitle").value.trim()) return toast("Type a goal first");
    await api("/api/goals",{method:"POST",body:{title:$("goalTitle").value}}); toast("Goal added"); render(); };
},
async radar(c){
  const d=await api("/api/problem-radar");
  c.innerHTML=`<div class="page-head"><h1>AI ProblemRadar</h1>
    <p>Operational intelligence from live data: repeated issues, blocked work, approval bottlenecks and overdue tasks — with suggested next steps for human review.</p></div>`+
    (d.insights.length?d.insights.map(i=>`<div class="ticket pri-${i.severity==="High"?"High":"Normal"}">
      <div class="row between"><div><span class="badge dept">${esc(i.type)}</span>
      <span class="badge ${i.severity==="High"?"bad":"warn"}">${esc(i.severity)} severity</span></div></div>
      <div class="ticket-title">${esc(i.title)}</div>
      <p class="small muted" style="margin-top:6px">${esc(i.suggestion)}</p></div>`).join("")
      :'<div class="card empty"><span class="e-ico"></span>No operational problems detected. Submit a few similar requests and ProblemRadar will group them.</div>');
},
async audit(c){
  try{ const d=await api("/api/audit");
    c.innerHTML=`<div class="page-head"><h1>Audit Log</h1><p>Every sign-in, ticket, approval and integration event — recorded.</p></div><div class="card">${d.audit.map(a=>
      `<div class="audit-item">
       <b>${esc(a.actor)}</b> — ${esc(a.action)}<div class="tiny muted">${new Date(a.created_at).toLocaleString()}</div></div>`).join("")}</div>`;
  }catch(e){ c.innerHTML=`<h1>Audit Log</h1><div class="card">${esc(e.message)} for role <b>${user.role}</b>. Sign in as HR Manager or Super Admin.</div>`; }
}};
showHome();
if(token && user){ $("homeSignInBtn").textContent="Open dashboard"; $("homeSignInBtn").onclick=enterApp;
  $("heroDemoBtn").textContent="Open live dashboard"; $("heroDemoBtn").onclick=enterApp; }
