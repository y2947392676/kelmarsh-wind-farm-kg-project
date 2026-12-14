/* Task 2 evaluation page: shows the held-out scores, the scored errors and the Q5 coverage of Task 2
   without recomputing anything.
   Data: GET /api/kg/task2/evaluation -> methods (Task2/eval/results/scores.json, written by
   build/04_score.py), errors (errors.csv, same script), funnel and channels (Task2/out/results/
   coverage_events.csv and coverage_channels.csv, written by build/07_coverage.py).
   Sections: four headline numbers, the score table with 95% bootstrap intervals, F1 per relation
   type, error counts by type, the list of scored errors per method, the coverage funnel of the 547
   alarms, and the greedy what-if of 8 more SCADA channels (15 -> 159 events; those channels are not
   in the graph).
   Task 2 评估页：展示 Task 2 的留出样本评分、错误和 Q5 覆盖率，不重新计算。
   数据：GET /api/kg/task2/evaluation -> methods（scores.json，由 build/04_score.py 写出）、errors（errors.csv，
   同一脚本）、funnel 和 channels（coverage_events.csv、coverage_channels.csv，由 build/07_coverage.py 写出）。
   内容：四个主要数字、带 95% bootstrap 区间的评分表、各关系类型的 F1、按类型统计的错误数、每种方法的错误清单、
   547 条告警的覆盖漏斗，以及再加 8 个 SCADA 通道的贪心试算（15 -> 159 条事件；这些通道不在图谱中）。 */
(async () => {
    const { api, fmt, esc, table, chart, axis, baseOption, T } = window.kg;
    const L = window.kgI18n;
    const d = await api("task2/evaluation");
    if (!d.available) {
        document.getElementById("evMissing").hidden = false;
        document.getElementById("evBody").hidden = true;
        return;
    }
    const M = d.methods, METHODS = ["baseline", "llm"];
    const COL = { baseline: "#94A3B8", llm: "#38BDF8" };
    const f3 = (x) => (x === null || x === undefined ? "–" : Number(x).toFixed(3));
    const ci = (b, k) => (b && b[k] ? `[${f3(b[k][0])}, ${f3(b[k][1])}]` : "");
    const relChart = chart(document.getElementById("relChart"));
    const errChart = chart(document.getElementById("errChart"));
    const funnelChart = chart(document.getElementById("funnelChart"));
    const channelChart = chart(document.getElementById("channelChart"));
    let errMethod = "baseline";

    /* one scored item of errors.csv: a relation [text, type, subject, object] or an entity {spans, type/id}
       errors.csv 中的一项：关系 [文本, 类型, 主语, 宾语] 或实体 {原文片段, 类型/编号} */
    function item(x) {
        if (Array.isArray(x)) return `<code>${esc(x[2])}</code> <span class="kg-muted">${esc(x[1])}</span> <code>${esc(x[3])}</code>`;
        if (x && typeof x === "object") {
            const spans = (x.spans || []).map((s) => `“${esc(s)}”`).join(", ");
            const tail = x.type || x.id || x.gold || "";
            const extra = x.pred ? ` <span class="kg-muted">${T("ev.methodSaid")}</span> <code>${esc(x.pred)}</code>` : "";
            return `${spans} ${tail ? `<code>${esc(tail)}</code>` : ""}${extra}`;
        }
        return esc(String(x));
    }

    function render() {
        const b = M.baseline, l = M.llm;
        document.getElementById("evKpis").innerHTML = `
            <div class="kg-kpi"><span>${T("ev.kTexts")}</span><strong>${b.texts}</strong><em>${T("ev.kTextsSub")}</em></div>
            <div class="kg-kpi"><span>${T("ev.kRel")}</span><strong>${f3(b.relations.all.f1)} → ${f3(l.relations.all.f1)}</strong><em>${T("ev.baseline")} → ${T("ev.llm")}</em></div>
            <div class="kg-kpi"><span>${T("ev.kEnt")}</span><strong>${f3(b.entities.all.f1)} → ${f3(l.entities.all.f1)}</strong><em>${T("ev.baseline")} → ${T("ev.llm")}</em></div>
            <div class="kg-kpi"><span>${T("ev.kMatch")}</span><strong>${b.matching.correct}/${b.matching.checked} → ${l.matching.correct}/${l.matching.checked}</strong><em>${T("ev.kMatchSub")}</em></div>`;

        const rows = [];
        for (const m of METHODS) {
            const s = M[m];
            for (const [lvl, key, src] of [["ev.lComp", "component", "entities"], ["ev.lCond", "condition", "entities"],
                ["ev.lEnt", "all", "entities"], ["ev.lRel", "all", "relations"]]) {
                const v = s[src][key];
                const band = key === "all" ? ci(s.bootstrap, src === "entities" ? "entities_f1_95" : "relations_f1_95") : "";
                rows.push({ method: m, level: lvl, ...v, band });
            }
        }
        table(document.getElementById("scoreTable"), [
            { labelText: T("ev.method"), render: (r) => T(`ev.${r.method}`) },
            { labelText: T("ev.level"), render: (r) => T(r.level) },
            { labelText: T("ev.correct"), num: true, render: (r) => fmt(r.correct) },
            { labelText: T("ev.incorrect"), num: true, render: (r) => fmt(r.incorrect) },
            { labelText: T("ev.missed"), num: true, render: (r) => fmt(r.missed) },
            { labelText: "P", num: true, render: (r) => f3(r.precision) },
            { labelText: "R", num: true, render: (r) => f3(r.recall) },
            { labelText: "F1", num: true, render: (r) => `<strong>${f3(r.f1)}</strong>` },
            { labelText: T("ev.ci"), num: true, render: (r) => `<span class="kg-muted kg-small">${r.band}</span>` }], rows);

        const types = Object.keys(b.relations).filter((k) => k !== "all");
        relChart.setOption({ ...baseOption(), tooltip: { ...baseOption().tooltip, valueFormatter: f3 },
            xAxis: { type: "category", data: types, ...axis, axisLabel: { color: "#CBD5E1", fontSize: 10, interval: 0 } },
            yAxis: { type: "value", min: 0.6, max: 1, ...axis },
            series: METHODS.map((m) => ({ name: T(`ev.${m}`), type: "bar", itemStyle: { color: COL[m] },
                label: { show: true, position: "top", color: "#CBD5E1", fontSize: 10, formatter: (p) => f3(p.value) },
                data: types.map((t) => M[m].relations[t].f1) })) }, true);

        const errTypes = [...new Set(d.errors.map((e) => e.error))].sort();
        errChart.setOption({ ...baseOption(), grid: { left: 10, right: 30, top: 30, bottom: 10, containLabel: true },
            xAxis: { type: "value", minInterval: 1, ...axis },
            yAxis: { type: "category", data: errTypes, ...axis, axisLabel: { color: "#CBD5E1", fontSize: 11 } },
            series: METHODS.map((m) => ({ name: T(`ev.${m}`), type: "bar", itemStyle: { color: COL[m] },
                label: { show: true, position: "right", color: "#CBD5E1", fontSize: 10, formatter: (p) => (p.value ? p.value : "") },
                data: errTypes.map((t) => d.errors.filter((e) => e.method === m && e.error === t).length) })) }, true);

        document.querySelectorAll("#errTabs .kg-tab").forEach((b) => {
            const n = d.errors.filter((e) => e.method === b.dataset.method).length;
            b.textContent = `${T(`ev.${b.dataset.method}`)} (${n})`;
            b.classList.toggle("is-active", b.dataset.method === errMethod);
        });
        table(document.getElementById("errTable"), [
            { labelText: T("ev.text"), render: (r) => `<code>${esc(r.text_id)}</code><br><span class="kg-small">${esc(r.text)}</span>` },
            { labelText: T("ev.kind"), render: (r) => T(`ev.kind.${r.kind}`) },
            { labelText: T("ev.error"), render: (r) => `<span class="kg-status ${r.error.endsWith("missed") ? "" : "wrong"}">${esc(r.error)}</span>` },
            { labelText: T("ev.item"), render: (r) => item(r.item) }], d.errors.filter((e) => e.method === errMethod), { empty: "ev.noErrors" });

        const fl = d.funnel;
        funnelChart.setOption({ ...baseOption(), tooltip: { ...baseOption().tooltip, trigger: "item",
                formatter: (p) => `${esc(T(`ev.f.${fl[p.dataIndex].step}`))}<br>${fmt(p.value)} ${T("ev.events")} · ${fl[p.dataIndex].codes} ${T("ev.codes")}` },
            grid: { left: 10, right: 60, top: 10, bottom: 10, containLabel: true },
            xAxis: { type: "log", min: 1, ...axis },
            yAxis: { type: "category", inverse: true, data: fl.map((f) => T(`ev.fs.${f.step}`)), ...axis, axisLabel: { color: "#CBD5E1", fontSize: 12 } },
            series: [{ type: "bar", data: fl.map((f) => f.events), itemStyle: { color: "#38BDF8" },
                label: { show: true, position: "right", color: "#F5F5F7", formatter: (p) => fmt(p.value) } }] }, true);

        const ch = d.channels;
        channelChart.setOption({ ...baseOption(), tooltip: { ...baseOption().tooltip, trigger: "axis",
                formatter: (ps) => { const r = ch[ps[0].dataIndex]; return `${esc(r.step === 0 ? T("ev.ch0") : r.column)}<br>+${r.new_events} → ${r.total_events} ${T("ev.events")}`; } },
            grid: { left: 10, right: 30, top: 30, bottom: 10, containLabel: true },
            xAxis: { type: "category", data: ch.map((r) => (r.step === 0 ? "Task 1" : `+${r.step}`)), ...axis },
            yAxis: { type: "value", ...axis },
            series: [{ type: "line", step: "end", data: ch.map((r) => r.total_events), itemStyle: { color: "#F59E0B" }, areaStyle: { opacity: 0.12 },
                label: { show: true, position: "top", color: "#F5F5F7", fontSize: 11 } }] }, true);

        table(document.getElementById("channelTable"), [
            { labelText: "#", render: (r) => (r.step === 0 ? "Task 1" : `+${r.step}`) },
            { labelText: T("ev.column"), render: (r) => (r.step === 0 ? T("ev.ch0") : esc(r.column)) },
            { labelText: T("ev.newEvents"), num: true, render: (r) => fmt(r.new_events) },
            { labelText: T("ev.total"), num: true, render: (r) => `<strong>${fmt(r.total_events)}</strong>` }], ch);

        document.getElementById("evFiles").textContent = Object.values(d.files).join(" · ");
    }

    document.getElementById("errTabs").addEventListener("click", (e) => {
        const b = e.target.closest(".kg-tab");
        if (!b) return;
        errMethod = b.dataset.method;
        render();
    });
    render();
    L.onChange(render);
})();
