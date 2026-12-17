// Draws the owner's charts with Chart.js. Every chart also has a table under it.

{
  const D = JSON.parse(document.getElementById("chart-data").textContent),
    css = getComputedStyle(document.documentElement),
    ink = css.getPropertyValue("--ink").trim(),
    COLOURS = [css.getPropertyValue("--pink").trim(), css.getPropertyValue("--chart-2").trim()],
    dollars = (n) => "$" + n.toLocaleString("en-AU", { maximumFractionDigits: 2 });

  // Long names go on two lines, so the bars keep their room on a phone
  const wrap = (name) =>
    name.split(" ").reduce((lines, word) => {
      const last = lines[lines.length - 1];
      if (last && (last + " " + word).length <= 16) lines[lines.length - 1] = last + " " + word;
      else lines.push(word);
      return lines;
    }, []);

  Chart.defaults.font.family = "Onest, system-ui, sans-serif";
  Chart.defaults.font.size = 13;
  Chart.defaults.color = ink;
  if (matchMedia("(prefers-reduced-motion:reduce)").matches) Chart.defaults.animation = false;

  document.querySelectorAll("canvas[data-chart]").forEach((canvas) => {
    const key = canvas.dataset.chart,
      { labels, series } = D[key],
      sideways = !labels.some((l) => /\d{4}$/.test(l)), // Everything that is not one bar for each month
      money = key == "income",
      two = series.length > 1,
      values = { beginAtZero: true, stacked: two, grid: { color: "#0b2a4a1f" }, border: { display: false } },
      names = { stacked: two, grid: { display: false }, border: { color: "#0b2a4a55" } };
    values.ticks = money ? { callback: dollars, maxTicksLimit: 6 } : { precision: 0, maxTicksLimit: 6 };
    if (sideways) names.ticks = { autoSkip: false };
    else names.ticks = { maxRotation: 0, callback: (v) => labels[v].split(" ") };
    new Chart(canvas, {
      type: "bar",
      data: {
        labels: sideways ? labels.map(wrap) : labels,
        datasets: series.map((s, i) => ({
          label: s.name,
          data: s.values,
          backgroundColor: COLOURS[i],
          maxBarThickness: 24,
          borderRadius: !two || i ? 4 : 0,
          borderColor: "#fff",
          borderWidth: i ? { bottom: 2 } : 0, // A white gap between the two parts
          borderSkipped: i ? false : "start",
        })),
      },
      options: {
        indexAxis: sideways ? "y" : "x",
        maintainAspectRatio: false,
        interaction: { mode: "index", axis: sideways ? "y" : "x", intersect: false },
        scales: sideways ? { x: values, y: names } : { x: names, y: values },
        plugins: {
          legend: { display: two, align: "start", labels: { boxWidth: 12, boxHeight: 12 } },
          tooltip: {
            backgroundColor: ink,
            padding: 10,
            callbacks: {
              title: (items) => labels[items[0].dataIndex],
              label: (item) => ` ${item.dataset.label}: ${money ? dollars(item.raw) : item.raw}`,
            },
          },
        },
      },
    });
  });
}
