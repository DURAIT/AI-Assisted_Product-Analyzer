import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

const COLORS = ["#1d4ed8", "#4b6a3a", "#0ea5e9", "#f59e0b", "#84a35c", "#f43f5e", "#0f766e"];
const axis = { stroke: "#6b7280", fontSize: 12 };
const grid = <CartesianGrid stroke="#e5e9f2" strokeDasharray="3 3" />;

function Box({ title, children }) {
  return (
    <div className="card">
      <h3>{title}</h3>
      <div style={{ height: 270 }}>
        <ResponsiveContainer>{children}</ResponsiveContainer>
      </div>
    </div>
  );
}

export default function Charts({ data }) {
  const { price_trend, platform_stats, brand_share, rating_distribution } = data;
  const platforms = price_trend.length ? Object.keys(price_trend[0]).filter((k) => k !== "week") : [];
  return (
    <div className="grid g2 mt">
      <Box title="📈 Price trend (last 12 weeks, ₹)">
        <LineChart data={price_trend}>
          {grid}
          <XAxis dataKey="week" {...axis} />
          <YAxis {...axis} domain={["auto", "auto"]} />
          <Tooltip /><Legend />
          {platforms.map((p, i) => (
            <Line key={p} type="monotone" dataKey={p} stroke={COLORS[i % COLORS.length]} strokeWidth={2.5} dot={false} />
          ))}
        </LineChart>
      </Box>
      <Box title="🏷 Categories — brand / seller share">
        <PieChart>
          <Pie data={brand_share} dataKey="value" nameKey="name" innerRadius={55} outerRadius={95} paddingAngle={3} label>
            {brand_share.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} stroke="none" />)}
          </Pie>
          <Tooltip /><Legend />
        </PieChart>
      </Box>
      <Box title="⭐ Average rating by platform">
        <BarChart data={platform_stats}>
          {grid}
          <XAxis dataKey="platform" {...axis} />
          <YAxis {...axis} domain={[0, 5]} />
          <Tooltip />
          <Bar dataKey="avg_rating" name="Avg rating" radius={[8, 8, 0, 0]}>
            {platform_stats.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
          </Bar>
        </BarChart>
      </Box>
      <Box title="🗣 Customer review ratings (star counts)">
        <BarChart data={rating_distribution}>
          {grid}
          <XAxis dataKey="name" {...axis} />
          <YAxis {...axis} allowDecimals={false} />
          <Tooltip />
          <Bar dataKey="value" name="Reviews" fill="#4b6a3a" radius={[8, 8, 0, 0]} />
        </BarChart>
      </Box>
    </div>
  );
}
