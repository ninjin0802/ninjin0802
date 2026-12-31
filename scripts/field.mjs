// この半年（26 週）のコントリビューションを、横長の切手 1 枚に描いて field.svg に書き出す。
// 使い方: GITHUB_TOKEN=... node scripts/field.mjs [出力先のフォルダ]
// 1 日が 1 つの点。多い日ほど大きい。いちばん多い日だけ朱色にして輪で囲む。
import { writeFileSync, mkdirSync } from "node:fs";
import assert from "node:assert";

const login = process.env.GITHUB_REPOSITORY_OWNER || "ninjin0802";
const token = process.env.GITHUB_TOKEN || process.env.GH_TOKEN;
const out = process.argv[2] || "dist";

// 色と目打ちは scripts/stamps.py とそろえる
const RED = "#f0682a", YELLOW = "#f7c83c", INK = "#141d4a", PAPER = "#fbfbf9";
const PITCH = 24, HOLE = 6.5, MARGIN = 28, W = 1680, H = 504;
const RADIUS = { NONE: 3, FIRST_QUARTILE: 8, SECOND_QUARTILE: 12, THIRD_QUARTILE: 16, FOURTH_QUARTILE: 20 };
const WEEKS = 26, P = 48, X0 = 118, Y0 = 134; // 描く週の数、点の間隔、最初の点の位置

async function fetchDays() {
  const query = `query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel weekday}}}}}}`;
  const res = await fetch("https://api.github.com/graphql", {
    method: "POST",
    headers: { authorization: `bearer ${token}`, "content-type": "application/json", "user-agent": "profile-field" },
    body: JSON.stringify({ query, variables: { login } }),
  });
  const json = await res.json();
  if (!res.ok || json.errors) throw new Error(`GitHub API: ${res.status} ${JSON.stringify(json.errors ?? json)}`);
  return json.data.user.contributionsCollection.contributionCalendar;
}

function perforated() {
  const g = (PITCH - 2 * HOLE) / 2, d = 2 * HOLE;
  const side = (x, y, len) => `l${x * g} ${y * g}a${HOLE} ${HOLE} 0 0 0 ${x * d} ${y * d}l${x * g} ${y * g}`.repeat(len / PITCH);
  return `M0 0${side(1, 0, W)}${side(0, 1, H)}${side(-1, 0, W)}${side(0, -1, H)}z`;
}

function render(cal) {
  const weeks = cal.weeks.slice(-WEEKS), days = weeks.flatMap((w) => w.contributionDays);
  const total = days.reduce((a, d) => a + d.contributionCount, 0);
  const best = days.reduce((a, d) => (d.contributionCount > a.contributionCount ? d : a), days[0]);
  let dots = "", months = "", n = 0, prevMonth = -1;
  weeks.forEach((w, i) => {
    const x = X0 + i * P, m = +w.contributionDays[0].date.slice(5, 7);
    if (m !== prevMonth && w.contributionDays[0].weekday === 0) { months += `<text x="${x}" y="88" text-anchor="middle">${m}月</text>`; prevMonth = m; }
    for (const d of w.contributionDays) {
      const y = Y0 + d.weekday * P, top = d === best && d.contributionCount > 0;
      dots += `<circle cx="${x}" cy="${y}" r="${RADIUS[d.contributionLevel]}"${top ? ` fill="${RED}"` : ""}/>`;
      if (top) dots += `<circle cx="${x}" cy="${y}" r="29" fill="none" stroke="${RED}" stroke-width="5"/>`;
      n++;
    }
  });
  assert.equal(n, days.length, "描いた点の数が日数と合わない");
  const [, bm, bd] = best.date.split("-").map(Number), tx = X0 + WEEKS * P + 6, sum = total.toLocaleString("en-US");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-labelledby="t">
<title id="t">${login} のこの半年のコントリビューションは ${sum} 回。いちばん多かった日は ${bm}月${bd}日の ${best.contributionCount} 回。</title>
<style>text{font:700 26px "Hiragino Sans","Noto Sans JP","Yu Gothic",system-ui,sans-serif;fill:${INK}}</style>
<path d="${perforated()}" fill="${PAPER}" stroke="#8b93a7" stroke-opacity=".55" stroke-width="1.5"/>
<rect x="${MARGIN}" y="${MARGIN}" width="${W - 2 * MARGIN}" height="${H - 2 * MARGIN}" fill="${YELLOW}"/>
${months}
<g fill="${INK}">${dots}</g>
<text x="${tx}" y="144">この半年で</text>
<text x="${tx}" y="226" style="font-size:84px" textLength="${Math.min(230, sum.length * 50)}" lengthAdjust="spacingAndGlyphs">${sum}</text>
<text x="${tx}" y="270" style="font-size:23px">コントリビューション</text>
<text x="${tx}" y="384">いちばん多い日</text>
<text x="${tx}" y="428">${bm}月${bd}日　${best.contributionCount} 回</text>
</svg>
`;
}

const cal = await fetchDays();
mkdirSync(out, { recursive: true });
writeFileSync(`${out}/field.svg`, render(cal));
console.log(`${login}: ${cal.totalContributions} contributions in the last year → ${out}/field.svg`);
