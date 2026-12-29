"use strict";
const $ = id => document.getElementById(id);
const n = x => Math.round(x).toLocaleString("zh-CN");
const mean = arr => arr.reduce((a,b) => a + b, 0) / arr.length;
const names = {ridge:"岭回归", last_week:"上周同日", four_weeks:"近四周同日均值"};
const weeks = [];
for (let i = 0; i < data.daily.length; i += 7) weeks.push(data.daily.slice(i, i+7));
const mae = (week, key) => mean(week.map(r => Math.abs(r[key] - r.actual)));
const metric = (title, value, note) => "<div><span>" + title + "</span><b>" + value + "</b><small>" + note + "</small></div>";
const score = key => data.metrics.find(m => m.model === key);
const peak = data.daily.reduce((a,b) => Math.abs(a.ridge-a.actual)>Math.abs(b.ridge-b.actual) ? a : b);
const peakWeek = weeks.findIndex(w => w.includes(peak));
let selected = peakWeek;
let diff = [];
const range = (w, sep = " 至 ") => w[0].date.slice(5) + sep + w[6].date.slice(5);

function draw() {
  const width = Math.max(240, $("chart").clientWidth);
  const small = width < 560;
  const h = small ? 218 : 224;
  const left = small ? 34 : 48, top = 14, bottom = h-28;
  const step = (width-left-6) / weeks.length;
  const low = Math.min(-200, Math.floor(Math.min(...diff)/250)*250);
  const high = Math.max(200, Math.ceil(Math.max(...diff)/250)*250);
  const y = v => top + (high-v)/(high-low)*(bottom-top);
  const maxIndex = diff.indexOf(Math.max(...diff));
  const minIndex = diff.indexOf(Math.min(...diff));
  let svg = '<svg aria-label="52 周的预测误差差额。可使用下方周次选择器逐周浏览。" role="img" viewBox="0 0 '+width+' '+h+'" font-size="'+(small?10:12)+'">';
  for (const tick of [high,0,low]) {
    svg += '<line x1="'+left+'" x2="'+width+'" y1="'+y(tick)+'" y2="'+y(tick)+'" stroke="'+(tick ? "#d4dee2" : "#617b90")+'" />';
    svg += '<text text-anchor="end" x="'+(left-5)+'" y="'+(y(tick)+4)+'">'+tick+'</text>';
  }
  diff.forEach((v,i) => {
    const x = left + i * step;
    const color = v >= 0 ? "var(--accent)" : "var(--old)";
    const fill = i === selected ? "#dce7f6" : "transparent";
    const label = range(weeks[i]) + "　" + (v >= 0 ? "减少 " : "增加 ") + n(Math.abs(v)) + " 次";
    svg += '<g data-week="'+i+'"><title>'+label+'</title><rect class="hot" x="'+x+'" y="'+top+'" width="'+step+'" height="'+(bottom-top)+'" fill="'+fill+'"/>';
    svg += '<rect x="'+(x+step*.13)+'" y="'+Math.min(y(0),y(v))+'" width="'+step*.74+'" height="'+Math.max(.8,Math.abs(y(0)-y(v)))+'" fill="'+color+'"/></g>';
    if (i%13===0) svg += '<text x="'+x+'" y="'+(h-7)+'">'+(i/13*3+1)+' 月</text>';
  });
  $("chart").innerHTML = svg + "</svg>";
  $("graphNote").textContent = "相较基准，" + range(weeks[maxIndex]) + " 的日均绝对误差减少了 " + n(diff[maxIndex]) + " 次。" + range(weeks[minIndex]) + " 则增加了 " + n(-diff[minIndex]) + " 次。";
}

function select(i) {
  selected = i;
  $("week").value = String(i);
  const week = weeks[i], base = $("base").value;
  const a = mae(week, "ridge"), b = mae(week, base);
  $("comment").textContent = range(week) + "，岭回归日均绝对误差 " + n(a) + " 次，" + names[base] + "法为 " + n(b) + " 次。表中数值已四舍五入。";
  const largest = Math.max(...week.map(r => Math.abs(r.ridge-r.actual)));
  $("days").innerHTML = week.map(r => {
    const abs = Math.abs(r.ridge-r.actual);
    return '<tr class="'+ (abs === largest ? "peak" : "") +'"><td>'+r.date.slice(5)+'</td><td>'+n(r.actual)+'</td><td>'+n(r.ridge)+'</td><td>'+n(r[base])+'</td><td class="mark">'+n(abs)+'</td></tr>';
  }).join("");
  draw();
}

function render() {
  const base = $("base").value;
  const b = score(base), m = score("ridge");
  diff = weeks.map(w => mae(w, base) - mae(w, "ridge"));
  $("summary").innerHTML = [
    metric("岭回归日均绝对误差", n(m.mae) + " 次", "52 周，共 " + m.days + " 个预测日"),
    metric("较基准下降", (100*(1-m.mae/b.mae)).toFixed(2)+"%", "基准日均误差 " + n(b.mae) + " 次"),
    metric("优于基准的周数", diff.filter(x=>x>0).length + " / 52", "按当周 7 天的绝对误差均值")
  ].join("");
  select(selected);
}
$("week").innerHTML = weeks.map((w,i) => '<option value="'+i+'">'+range(w)+'</option>').join("");
$("scores").innerHTML = data.metrics.map(r=>'<tr><td>'+names[r.model]+'</td><td class="mark">'+r.mae.toFixed(1)+'</td><td>'+r.wape_pct.toFixed(2)+'%</td><td>'+r.bias.toFixed(1)+'</td><td>'+n(r.p90_abs_error)+'</td></tr>').join("");
$("base").addEventListener("change", render);
$("week").addEventListener("change", e => select(Number(e.target.value)));
$("chart").addEventListener("click", e => {
  const g = e.target.closest("g[data-week]");
  if (g) select(Number(g.dataset.week));
});
$("best").addEventListener("click", () => select(diff.indexOf(Math.max(...diff))));
$("worst").addEventListener("click", () => select(diff.indexOf(Math.min(...diff))));
$("outlier").addEventListener("click", () => select(peakWeek));
render();
window.addEventListener("resize", draw);
