"use strict";
const $ = id => document.getElementById(id);
const words = {
  zh: {
    local:"本机运行", heading:"重新安排今天的任务", lead:"时间有变？保留已做的工作，看看剩下的时间能完成什么。",
    example:"载入示例", load:"导入 JSON", save:"保存任务", input:"任务清单", window:"总时间（分钟）", reserve:"预留（分钟）",
    name:"任务名称", finished:"完成", needs_estimate:"需更新预估", estimate:"预计分钟", done:"已用", value:"分值", add:"＋  添加任务", undo:"撤销删除", remove:"移除任务",
    legend:"总时间包含已用时间。每项按完成价值打 1–10 分，分值越高越重要。勾选代表已完成。用完预计时间仍未完成时，请上调预计分钟。",
    result:"建议新增安排", minutes:"分钟", past:"已用", future:"新安排", free:"剩余含预留",
    items:"排程明细", export:"导出文本", selected:"建议完成", deferred:"暂缓", completed:"已完成",
    method:"为什么这样安排？", empty:"暂时没有任务。", point:"分", min:"分钟", spent:"已用", left:"还需",extra:"需延长",
    explain:"先扣除全部已用时间和预留时间，再从未完成的任务中选出能完整做完、合计分值最高的一组。同分时依次优先接续更多已开始的任务、用时更短和列表靠前的任务。暂缓项标出的延长时间以保留全部已选任务和预留为前提，每项单独计算。输出是任务集合，未考虑先后依赖或固定时段。",
    privacy:"输入只交给本机排程程序计算。刷新或退出会清空未保存的修改。示例中的会议室调试任务和时长均为虚构。",
    summary:"项入选，预留", over:"已用时间超出窗口", lost:"预留时间缺口", replace:"用新清单替换当前内容？未保存的更改会丢失。",
    bad:"请填写有效名称、整数分钟数和 1–10 的分值。", offline:"无法连接本机程序，请检查启动窗口。", invalid:"无法导入，请核对 JSON 字段与格式。",
    require:"请使用不超过 128 KiB 的 JSON 文件。", error:"请检查输入", pending:"正在计算…", sample:"会议室联调示例", custom:"自定义清单"
  },
  en: {
    local:"Local only", heading:"Replan your day", lead:"Keep completed work and see what still fits when time changes.",
    example:"Load sample", load:"Import JSON", save:"Save tasks", input:"Task list", window:"Total minutes", reserve:"Reserve (min)",
    name:"Task", finished:"Done", needs_estimate:"Update estimate", estimate:"Est. min", done:"Spent", value:"Value", add:"+ Add task", undo:"Undo removal", remove:"Remove task",
    legend:"Total minutes include time already spent. Score each task from 1 to 10. Tick completed tasks. If a task runs long, increase its total estimate.",
    result:"New work", minutes:"minutes", past:"Spent", future:"Planned", free:"Free incl. reserve",
    items:"Task breakdown", export:"Export text", selected:"Finish next", deferred:"Deferred", completed:"Completed",
    method:"How are tasks chosen?", empty:"There are no tasks yet.", point:"pts", min:"min", spent:"spent", left:"left",extra:"extend by",
    explain:"Subtract time spent and the reserve. Choose the set of unfinished tasks with the highest total value that fits in full. Ties favor resuming more tasks, then using less time, then earlier rows. For each deferred task, the extension preserves the current selection and reserve. The result is a set of tasks. Precedence constraints and appointments are outside this model.",
    privacy:"Calculations use the local process. Reloading or closing discards unsaved edits. All AV setup times and tasks in the example are fictional.",
    summary:"selected · reserve", over:"Already over by", lost:"Reserve shortfall", replace:"Replace the current list? Unsaved changes will be lost.",
    bad:"Enter a title, whole minutes and values from 1 to 10.", offline:"Cannot reach the local app. Check the launcher window.",
    invalid:"Cannot import this JSON. Check its fields and format.", require:"Choose a JSON file up to 128 KiB.",
    error:"Check the input", pending:"Calculating…", sample:"AV setup example", custom:"Custom list"
  }
};
const sampleNames = {mic:"Check each microphone",video:"Switch video sources",remote:"Check remote audio and echo",backup:"Test the backup laptop",labels:"Label spare cables"};
let lang = navigator.language.startsWith("zh") ? "zh" : "en";
let rows = [], historyRow = null, latest = null, changed = false, version = 0, timer, sampleMode = false;
let example;
const t = key => words[lang][key];
const fields = [["title","name"],["minutes","estimate"],["done","done"],["value","value"]];
const make = (tag, text) => {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  return el;
};
function message(text = "") {
  $("error").hidden = !text;
  $("error").textContent = text;
}
function download(file, text) {
  const anchor = make("a");
  anchor.href = URL.createObjectURL(new Blob([text], {type:"text/plain;charset=utf-8"}));
  anchor.download = file;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
}
function updateLabels() {
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  $("language").textContent = lang === "zh" ? "English" : "中文";
  document.querySelectorAll("[data-l]").forEach(el => el.textContent = t(el.dataset.l));
  $("counter").textContent = (sampleMode ? t("sample") : t("custom")) + " · " + rows.length;
  $("add").disabled = rows.length >= 100;
  $("undo").disabled = !historyRow || rows.length >= 100;
  document.querySelectorAll("#presets button").forEach(b => {
    b.setAttribute("aria-pressed", String(+$("minutes").value === +b.textContent));
    b.setAttribute("aria-label", b.textContent + " " + t("min"));
  });
}
function editRows() {
  $("tasks").replaceChildren();
  rows.forEach((job, index) => {
    const row = make("div");
    row.className = "task";
    const complete = make("input");
    complete.type = "checkbox";
    complete.className = "finished";
    complete.checked = Boolean(job.finished);
    complete.setAttribute("aria-label", t("finished") + " " + (index + 1));
    complete.onchange = () => { job.finished = complete.checked; refresh(); };
    row.append(complete);
    for (const [key, caption] of fields) {
      const label = make("label"), input = make("input");
      label.append(make("span", t(caption)), input);
      input.setAttribute("aria-label", t(caption) + " " + (index + 1));
      input.required = true;
      if (key === "title") input.maxLength = 120;
      else {
        input.type = "number";
        input.min = key === "done" ? 0 : 1;
        input.max = key === "value" ? 10 : 1440;
      }
      input.value = job[key] ?? 0;
      input.oninput = () => {
        job[key] = key === "title" ? input.value : (input.value === "" ? "" : input.valueAsNumber);
        refresh();
      };
      row.append(label);
    }
    const del = make("button","×");
    del.className = "remove";
    del.setAttribute("aria-label", t("remove") + " " + (index+1));
    del.onclick = () => {
      historyRow = {index, job};
      rows.splice(index, 1);
      editRows();
      refresh();
      $("undo").focus();
    };
    row.append(del);
    $("tasks").append(row);
  });
  updateLabels();
}
function draw(data, result) {
  latest = {data, result};
  $("save").disabled = $("report").disabled = false;
  $("planned").textContent = $("newTime").textContent = result.planned;
  $("spent").textContent = result.spent;
  $("free").textContent = result.free;
  $("points").textContent = result.value + " " + t("point");
  const times = [result.spent, result.planned, result.free];
  const span = Math.max(...times, data.minutes, 1);
  [...$("meter").children].forEach((el,i) => el.style.width = (100*times[i]/span) + "%");
  const lines = [];
  if (result.overrun) lines.push(t("over") + " " + result.overrun + " " + t("min"));
  if (result.reserve_lost) lines.push(t("lost") + " " + result.reserve_lost + " " + t("min"));
  $("warning").hidden = lines.length === 0;
  $("warning").textContent = lines.join(" · ");
  $("status").textContent = result.selected.length + " " + t("summary") + " " + (data.reserve || 0) + " " + t("min");
  const groups = $("groups");
  groups.replaceChildren();
  const all = new Map(data.tasks.map(j => [j.id, j]));
  for (const key of ["needs_estimate","selected","deferred","completed"]) {
    if (!result[key].length) continue;
    groups.append(make("h3", t(key) + " · " + result[key].length));
    for (const id of result[key]) {
      const job = all.get(id), done = job.done || 0, row = make("div");
      row.className = "item";
      let amount = (key === "completed" || key === "needs_estimate") ? t("spent") + " " + done : t("left") + " " + (job.minutes - done);
      if (key === "deferred") amount = t("extra") + " " + result.extra_minutes[id];
      row.append(make("span",job.title), make("small", amount + " " + t("min")));
      groups.append(row);
    }
  }
  if (!all.size) groups.append(make("p", t("empty")));
}
async function calculate(payload) {
  let reply;
  try {
    reply = await fetch("/plan", {method:"POST", body:payload, headers:{"Content-Type":"application/json"}});
  } catch { throw new Error(t("offline")); }
  const answer = await reply.json();
  if (!reply.ok) throw new Error(t("error") + " · " + (answer.error || t("invalid")));
  return answer;
}
function refresh(edit = true) {
  const seq = ++version;
  clearTimeout(timer);
  if (edit) { changed = true; sampleMode = false; }
  latest = null;
  message();
  updateLabels();
  $("save").disabled = $("report").disabled = true;
  for (const key of ["spent","planned","newTime","free","points"]) $(key).textContent = "–";
  $("groups").replaceChildren();
  $("warning").hidden = true;
  for (const el of $("meter").children) el.style.width = "0";
  if (document.querySelector("input:invalid") || rows.some(j => !j.title.trim())) {
    $("status").textContent = t("bad");
    return;
  }
  $("status").textContent = t("pending");
  const payload = JSON.stringify({minutes: +$("minutes").value, reserve: +$("reserve").value, tasks:rows});
  timer = setTimeout(async () => {
    try {
      const answer = await calculate(payload);
      if (seq === version) draw(answer.input, answer.result);
    } catch (err) {
      if (seq === version) { message(err.message); $("status").textContent = t("error"); }
    }
  }, 120);
}
function replaceData(data, isSample) {
  rows = data.tasks.map(job => ({done:0, ...job}));
  if (isSample && lang === "en") rows.forEach(j => j.title = sampleNames[j.id]);
  historyRow = null;
  sampleMode = isSample;
  changed = false;
  $("minutes").value = data.minutes;
  $("reserve").value = data.reserve ?? 0;
  editRows();
  refresh(false);
}
$("minutes").oninput = $("reserve").oninput = () => refresh();
document.querySelectorAll("#presets button").forEach(b => b.onclick = () => {
  $("minutes").value = b.textContent;
  refresh();
});
$("add").onclick = () => {
  if (rows.length >= 100) return;
  let n = 1;
  while (rows.some(j => j.id === "t"+n) || historyRow?.job.id === "t"+n) n++;
  rows.push({id:"t"+n, title:"", minutes:20, done:0, value:5});
  editRows();
  refresh();
  $("tasks").lastChild.querySelector("label input").focus();
};
$("undo").onclick = () => {
  if (!historyRow || rows.length >= 100) return;
  const job = historyRow.job;
  rows.splice(historyRow.index, 0, job);
  historyRow = null;
  editRows();
  refresh();
};
$("sample").onclick = () => {
  if (example && (!changed || confirm(t("replace")))) replaceData(example, true);
};
$("save").onclick = () => {
  if (latest) download("tasks.json",JSON.stringify(latest.data, null, 2));
};
$("report").onclick = () => {
  if (!latest) return;
  const lines = ["Replan Offline", t("window")+" "+latest.data.minutes,
    t("past")+" "+latest.result.spent, t("future")+" "+latest.result.planned,
    t("free")+" "+latest.result.free, $("status").textContent, $("warning").textContent];
  for (const el of $("groups").children) {
    lines.push(el.tagName === "H3" ? "\n"+el.textContent : el.innerText.replace(/\n/g,"  "));
  }
  download("schedule.txt", lines.join("\n"));
};
$("language").onclick = () => {
  lang = lang === "zh" ? "en" : "zh";
  if (sampleMode) rows.forEach((j,i) => j.title = lang === "en" ? sampleNames[j.id] : example.tasks[i].title);
  editRows();
  refresh(false);
};
$("load").onclick = () => $("file").click();
$("file").onchange = async e => {
  const file = e.target.files[0];
  if (!file) return;
  e.target.value = "";
  if (file.size > 131072) return message(t("require"));
  try {
    const answer = await calculate(await file.arrayBuffer());
    if (!changed || confirm(t("replace"))) replaceData(answer.input, false);
  } catch (err) { message(t("invalid") + " " + err.message); }
};
async function start() {
  updateLabels();
  try {
    const input = await fetch("/meeting.json");
    example = await input.json();
    if (!changed && version === 0) replaceData(example, true);
  } catch { message(t("offline")); }
}
start();
