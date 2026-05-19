# Apex Finance Dashboard

A god-level, enterprise-grade financial analytics dashboard built with modern web technologies. Features real-time KPIs, interactive charts, revenue forecasting, cash flow analysis, and team performance tracking.

![Next.js](https://img.shields.io/badge/Next.js-14-black?style=flat-square&logo=next.js)
![TypeScript](https://img.shields.io/badge/TypeScript-5.5-blue?style=flat-square&logo=typescript)
![Tailwind CSS](https://img.shields.io/badge/Tailwind-3.4-38bdf8?style=flat-square&logo=tailwindcss)

## Features

- **6 KPI Cards** — Revenue, profit, orders, AOV, customers, conversion rate with animated sparklines
- **Revenue & Profit Chart** — Area chart with monthly targets overlay
- **Revenue Forecast** — ML-style prediction with 90% confidence interval bands
- **Sales by Channel** — Stacked bar chart (online, retail, wholesale)
- **Cash Flow Analysis** — Composed chart with inflows, outflows & net position line
- **Sales Funnel** — Animated horizontal funnel with conversion rates
- **Category Donut** — Revenue distribution across product lines
- **Regional Performance** — Progress bars with growth percentages
- **Transactions Table** — Recent payments with status badges
- **Top Products** — Ranked list with revenue bars
- **Team Performance** — Quota attainment with progress indicators
- **Monthly Targets** — Goal tracking with progress visualization

## Tech Stack

| Technology | Purpose |
|-----------|---------|
| Next.js 14 | React framework (App Router) |
| TypeScript | Type safety |
| Tailwind CSS | Utility-first styling |
| Recharts | Chart library |
| Framer Motion | Animations & transitions |
| Lucide React | Icon library |

## Design

- **Dark theme** with glassmorphism cards
- **Ambient glow effects** and radial gradients
- **Smooth animations** — fade-in, slide, scale, spring counters
- **Custom scrollbars** and hover effects
- **Responsive grid** layout (12-column)
- **Inter font** with tabular numbers

## Getting Started

```bash
# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build

# Start production server
npm start
```

Open [http://localhost:3000](http://localhost:3000) to view the dashboard.

## Project Structure

```
├── app/
│   ├── globals.css          # Global styles + component classes
│   ├── layout.tsx           # Root layout with ambient effects
│   └── page.tsx             # Main dashboard page
├── components/
│   ├── charts/              # Chart components (7 charts + table)
│   ├── dashboard/           # KPI grid, products, team
│   ├── layout/              # Sidebar + Header
│   └── ui/                  # Reusable primitives (card, badge, etc.)
├── lib/
│   ├── data.ts              # Mock data layer (typed)
│   └── utils.ts             # Utility functions
└── tailwind.config.ts       # Custom theme configuration
```

## License

MIT
