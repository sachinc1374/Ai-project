// ============================================================================
// APEX FINANCE DASHBOARD — Mock Data Layer
// Realistic business/finance data for sales, revenue, forecasting
// ============================================================================

export interface KPIMetric {
  id: string;
  label: string;
  value: number;
  previousValue: number;
  change: number;
  format: "currency" | "number" | "percent";
  trend: number[];
  icon: string;
  color: "brand" | "emerald" | "violet" | "amber" | "cyan" | "rose";
}

export interface RevenueDataPoint {
  month: string;
  revenue: number;
  expenses: number;
  profit: number;
  target: number;
}

export interface SalesDataPoint {
  date: string;
  online: number;
  retail: number;
  wholesale: number;
}

export interface ForecastDataPoint {
  month: string;
  actual: number | null;
  forecast: number;
  upperBound: number;
  lowerBound: number;
}

export interface ProductPerformance {
  id: string;
  name: string;
  category: string;
  revenue: number;
  units: number;
  growth: number;
  margin: number;
}

export interface RegionData {
  region: string;
  revenue: number;
  growth: number;
  customers: number;
  color: string;
}

export interface Transaction {
  id: string;
  customer: string;
  amount: number;
  status: "completed" | "pending" | "failed";
  date: string;
  method: string;
  category: string;
}

export interface FunnelStage {
  stage: string;
  value: number;
  conversion: number;
  color: string;
}

export interface CashFlowData {
  month: string;
  inflow: number;
  outflow: number;
  net: number;
}

// ============================================================================
// KPI Metrics
// ============================================================================

export const kpiMetrics: KPIMetric[] = [
  {
    id: "total-revenue",
    label: "Total Revenue",
    value: 4_827_500,
    previousValue: 4_215_300,
    change: 14.5,
    format: "currency",
    trend: [62, 68, 65, 72, 78, 74, 82, 85, 88, 92, 89, 96],
    icon: "DollarSign",
    color: "brand",
  },
  {
    id: "net-profit",
    label: "Net Profit",
    value: 1_284_320,
    previousValue: 1_089_200,
    change: 17.9,
    format: "currency",
    trend: [45, 48, 52, 49, 55, 58, 62, 59, 65, 68, 72, 75],
    icon: "TrendingUp",
    color: "emerald",
  },
  {
    id: "total-orders",
    label: "Total Orders",
    value: 12_847,
    previousValue: 11_234,
    change: 14.3,
    format: "number",
    trend: [78, 82, 76, 85, 88, 92, 86, 94, 98, 95, 102, 108],
    icon: "ShoppingCart",
    color: "violet",
  },
  {
    id: "avg-order-value",
    label: "Avg Order Value",
    value: 376,
    previousValue: 352,
    change: 6.8,
    format: "currency",
    trend: [32, 34, 33, 36, 35, 38, 37, 39, 41, 40, 42, 44],
    icon: "Receipt",
    color: "amber",
  },
  {
    id: "customer-count",
    label: "Active Customers",
    value: 8_429,
    previousValue: 7_651,
    change: 10.2,
    format: "number",
    trend: [55, 58, 61, 59, 64, 67, 70, 68, 73, 76, 79, 82],
    icon: "Users",
    color: "cyan",
  },
  {
    id: "conversion-rate",
    label: "Conversion Rate",
    value: 4.8,
    previousValue: 4.2,
    change: 14.3,
    format: "percent",
    trend: [30, 32, 35, 33, 38, 36, 40, 42, 44, 43, 46, 48],
    icon: "Target",
    color: "rose",
  },
];

// ============================================================================
// Revenue Over Time (Monthly)
// ============================================================================

export const revenueData: RevenueDataPoint[] = [
  { month: "Jan", revenue: 320000, expenses: 198000, profit: 122000, target: 300000 },
  { month: "Feb", revenue: 345000, expenses: 205000, profit: 140000, target: 320000 },
  { month: "Mar", revenue: 398000, expenses: 225000, profit: 173000, target: 350000 },
  { month: "Apr", revenue: 375000, expenses: 218000, profit: 157000, target: 370000 },
  { month: "May", revenue: 425000, expenses: 240000, profit: 185000, target: 390000 },
  { month: "Jun", revenue: 468000, expenses: 258000, profit: 210000, target: 420000 },
  { month: "Jul", revenue: 445000, expenses: 248000, profit: 197000, target: 440000 },
  { month: "Aug", revenue: 492000, expenses: 265000, profit: 227000, target: 460000 },
  { month: "Sep", revenue: 518000, expenses: 278000, profit: 240000, target: 480000 },
  { month: "Oct", revenue: 495000, expenses: 270000, profit: 225000, target: 490000 },
  { month: "Nov", revenue: 542000, expenses: 285000, profit: 257000, target: 510000 },
  { month: "Dec", revenue: 580000, expenses: 298000, profit: 282000, target: 540000 },
];

// ============================================================================
// Daily Sales by Channel
// ============================================================================

export const salesByChannel: SalesDataPoint[] = [
  { date: "Mon", online: 42000, retail: 28000, wholesale: 18000 },
  { date: "Tue", online: 38000, retail: 32000, wholesale: 22000 },
  { date: "Wed", online: 45000, retail: 25000, wholesale: 20000 },
  { date: "Thu", online: 52000, retail: 30000, wholesale: 24000 },
  { date: "Fri", online: 58000, retail: 35000, wholesale: 28000 },
  { date: "Sat", online: 62000, retail: 42000, wholesale: 15000 },
  { date: "Sun", online: 48000, retail: 38000, wholesale: 12000 },
];

// ============================================================================
// Revenue Forecast (with confidence bands)
// ============================================================================

export const forecastData: ForecastDataPoint[] = [
  { month: "Jul", actual: 445000, forecast: 445000, upperBound: 445000, lowerBound: 445000 },
  { month: "Aug", actual: 492000, forecast: 488000, upperBound: 492000, lowerBound: 484000 },
  { month: "Sep", actual: 518000, forecast: 512000, upperBound: 518000, lowerBound: 506000 },
  { month: "Oct", actual: 495000, forecast: 530000, upperBound: 548000, lowerBound: 512000 },
  { month: "Nov", actual: 542000, forecast: 548000, upperBound: 572000, lowerBound: 524000 },
  { month: "Dec", actual: 580000, forecast: 575000, upperBound: 605000, lowerBound: 545000 },
  { month: "Jan '26", actual: null, forecast: 605000, upperBound: 648000, lowerBound: 562000 },
  { month: "Feb '26", actual: null, forecast: 632000, upperBound: 688000, lowerBound: 576000 },
  { month: "Mar '26", actual: null, forecast: 665000, upperBound: 735000, lowerBound: 595000 },
  { month: "Apr '26", actual: null, forecast: 698000, upperBound: 782000, lowerBound: 614000 },
  { month: "May '26", actual: null, forecast: 738000, upperBound: 838000, lowerBound: 638000 },
  { month: "Jun '26", actual: null, forecast: 785000, upperBound: 902000, lowerBound: 668000 },
];

// ============================================================================
// Top Products
// ============================================================================

export const topProducts: ProductPerformance[] = [
  { id: "1", name: "Enterprise Suite Pro", category: "Software", revenue: 892000, units: 1240, growth: 28.5, margin: 72.3 },
  { id: "2", name: "Cloud Infrastructure", category: "Services", revenue: 745000, units: 890, growth: 34.2, margin: 68.1 },
  { id: "3", name: "Analytics Platform", category: "Software", revenue: 623000, units: 2150, growth: 19.8, margin: 81.2 },
  { id: "4", name: "Security Gateway", category: "Hardware", revenue: 518000, units: 3200, growth: 12.4, margin: 45.7 },
  { id: "5", name: "API Marketplace", category: "Platform", revenue: 412000, units: 5800, growth: 42.1, margin: 88.4 },
  { id: "6", name: "Data Pipeline Pro", category: "Software", revenue: 385000, units: 1680, growth: 22.7, margin: 76.9 },
  { id: "7", name: "DevOps Toolkit", category: "Software", revenue: 298000, units: 920, growth: 15.3, margin: 69.5 },
  { id: "8", name: "Edge Computing", category: "Services", revenue: 267000, units: 450, growth: 56.8, margin: 52.1 },
];

// ============================================================================
// Regional Performance
// ============================================================================

export const regionData: RegionData[] = [
  { region: "North America", revenue: 2_180_000, growth: 18.2, customers: 3420, color: "#6366f1" },
  { region: "Europe", revenue: 1_420_000, growth: 12.5, customers: 2180, color: "#8b5cf6" },
  { region: "Asia Pacific", revenue: 890_000, growth: 32.1, customers: 1650, color: "#06b6d4" },
  { region: "Latin America", revenue: 245_000, growth: 28.7, customers: 720, color: "#10b981" },
  { region: "Middle East", revenue: 92_500, growth: 45.3, customers: 459, color: "#f59e0b" },
];

// ============================================================================
// Recent Transactions
// ============================================================================

export const recentTransactions: Transaction[] = [
  { id: "TXN-8847", customer: "Meridian Corp", amount: 124500, status: "completed", date: "2025-01-15", method: "Wire Transfer", category: "Enterprise" },
  { id: "TXN-8846", customer: "Atlas Digital", amount: 89200, status: "completed", date: "2025-01-15", method: "ACH", category: "SMB" },
  { id: "TXN-8845", customer: "Quantum Labs", amount: 67800, status: "pending", date: "2025-01-14", method: "Credit Card", category: "Startup" },
  { id: "TXN-8844", customer: "Nexus Holdings", amount: 215000, status: "completed", date: "2025-01-14", method: "Wire Transfer", category: "Enterprise" },
  { id: "TXN-8843", customer: "Cipher Systems", amount: 43200, status: "completed", date: "2025-01-13", method: "ACH", category: "SMB" },
  { id: "TXN-8842", customer: "Horizon AI", amount: 156700, status: "pending", date: "2025-01-13", method: "Wire Transfer", category: "Enterprise" },
  { id: "TXN-8841", customer: "Vertex Media", amount: 28900, status: "failed", date: "2025-01-12", method: "Credit Card", category: "SMB" },
  { id: "TXN-8840", customer: "Orbit Finance", amount: 342000, status: "completed", date: "2025-01-12", method: "Wire Transfer", category: "Enterprise" },
  { id: "TXN-8839", customer: "Prism Analytics", amount: 78500, status: "completed", date: "2025-01-11", method: "ACH", category: "Startup" },
  { id: "TXN-8838", customer: "Flux Networks", amount: 95600, status: "completed", date: "2025-01-11", method: "Wire Transfer", category: "SMB" },
];

// ============================================================================
// Sales Funnel
// ============================================================================

export const funnelData: FunnelStage[] = [
  { stage: "Visitors", value: 48500, conversion: 100, color: "#6366f1" },
  { stage: "Leads", value: 12400, conversion: 25.6, color: "#8b5cf6" },
  { stage: "Qualified", value: 5800, conversion: 46.8, color: "#a78bfa" },
  { stage: "Proposals", value: 2900, conversion: 50.0, color: "#c4b5fd" },
  { stage: "Negotiations", value: 1450, conversion: 50.0, color: "#10b981" },
  { stage: "Closed Won", value: 890, conversion: 61.4, color: "#34d399" },
];

// ============================================================================
// Cash Flow Data
// ============================================================================

export const cashFlowData: CashFlowData[] = [
  { month: "Jan", inflow: 385000, outflow: 248000, net: 137000 },
  { month: "Feb", inflow: 412000, outflow: 265000, net: 147000 },
  { month: "Mar", inflow: 468000, outflow: 298000, net: 170000 },
  { month: "Apr", inflow: 445000, outflow: 285000, net: 160000 },
  { month: "May", inflow: 498000, outflow: 312000, net: 186000 },
  { month: "Jun", inflow: 542000, outflow: 328000, net: 214000 },
  { month: "Jul", inflow: 518000, outflow: 315000, net: 203000 },
  { month: "Aug", inflow: 565000, outflow: 338000, net: 227000 },
  { month: "Sep", inflow: 598000, outflow: 352000, net: 246000 },
  { month: "Oct", inflow: 572000, outflow: 345000, net: 227000 },
  { month: "Nov", inflow: 625000, outflow: 368000, net: 257000 },
  { month: "Dec", inflow: 668000, outflow: 385000, net: 283000 },
];

// ============================================================================
// Revenue by Category (for donut chart)
// ============================================================================

export const revenueByCategory = [
  { name: "Software Licenses", value: 1_842_000, color: "#6366f1" },
  { name: "Cloud Services", value: 1_285_000, color: "#8b5cf6" },
  { name: "Consulting", value: 892_000, color: "#06b6d4" },
  { name: "Hardware", value: 518_000, color: "#10b981" },
  { name: "Support & Maint.", value: 290_500, color: "#f59e0b" },
];

// ============================================================================
// Monthly Targets & Actuals
// ============================================================================

export const monthlyTargets = {
  revenue: { target: 540000, actual: 580000, progress: 107.4 },
  newCustomers: { target: 850, actual: 920, progress: 108.2 },
  retention: { target: 94.0, actual: 96.2, progress: 102.3 },
  nps: { target: 72, actual: 78, progress: 108.3 },
};

// ============================================================================
// Team Performance
// ============================================================================

export const teamPerformance = [
  { name: "Sarah Chen", role: "VP Sales", deals: 24, revenue: 1_420_000, quota: 92 },
  { name: "Marcus Johnson", role: "Sr. AE", deals: 18, revenue: 985_000, quota: 115 },
  { name: "Elena Rodriguez", role: "AE", deals: 15, revenue: 742_000, quota: 88 },
  { name: "James Park", role: "Sr. AE", deals: 12, revenue: 628_000, quota: 78 },
  { name: "Aisha Patel", role: "AE", deals: 21, revenue: 534_000, quota: 105 },
];

// ============================================================================
// Expense Breakdown
// ============================================================================

export const expenseBreakdown = [
  { category: "Personnel", amount: 1_850_000, percent: 48.2, color: "#6366f1" },
  { category: "Infrastructure", amount: 720_000, percent: 18.8, color: "#8b5cf6" },
  { category: "Marketing", amount: 485_000, percent: 12.6, color: "#06b6d4" },
  { category: "R&D", amount: 420_000, percent: 10.9, color: "#10b981" },
  { category: "Operations", amount: 245_000, percent: 6.4, color: "#f59e0b" },
  { category: "Other", amount: 118_000, percent: 3.1, color: "#f43f5e" },
];
