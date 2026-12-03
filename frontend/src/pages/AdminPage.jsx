import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth, UserButton } from "@clerk/react";
import { BarChart3, ChefHat, ClipboardList, ExternalLink, IndianRupee, Menu as MenuIcon, ShieldCheck, ShoppingBag } from "lucide-react";
import { toast } from "sonner";
import { api, authHeaders, money } from "@/lib/api";
import MenuManager from "@/components/admin/MenuManager";
import OrderManager from "@/components/admin/OrderManager";
import AccessManager from "@/components/admin/AccessManager";

export default function AdminPage() {
  const { getToken } = useAuth();
  const [tab, setTab] = useState("dashboard");
  const [me, setMe] = useState(null); const [stats, setStats] = useState(null);
  const [denied, setDenied] = useState(false); const [loadError, setLoadError] = useState(false);
  const load = async () => {
    try {
      setLoadError(false); const headers = await authHeaders(getToken);
      const [member, dashboard] = await Promise.all([api.get("/me", { headers }), api.get("/admin/dashboard", { headers })]);
      if (member.data.role !== "admin") return setDenied(true);
      setMe(member.data); setStats(dashboard.data);
    } catch (error) {
      if (error.response?.status === 403) setDenied(true);
      else { setLoadError(true); toast.error("Could not load dashboard"); }
    }
  };
  useEffect(() => { load(); }, []);
  if (denied) return <main className="access-denied" data-testid="admin-access-denied"><ShieldCheck /><h1>Admin approval required</h1><p>Your account is signed in, but it does not have permission to enter the kitchen dashboard.</p><Link to="/" className="primary-button" data-testid="denied-home-link">Back to website</Link></main>;
  if (loadError) return <main className="access-denied" data-testid="admin-load-error"><h1>Dashboard unavailable</h1><p>Please retry in a moment.</p><button className="primary-button" onClick={load} data-testid="admin-retry-button">Retry</button></main>;
  if (!stats) return <div className="page-loader" data-testid="admin-loading">Opening the kitchen dashboard…</div>;
  const navigation = [["dashboard", BarChart3, "Dashboard"], ["orders", ClipboardList, "Orders"], ["menu", ChefHat, "Menu"], ["access", ShieldCheck, "Access"]];
  return <div className="admin-shell"><aside className="admin-sidebar"><Link to="/" className="admin-brand" data-testid="admin-brand-link"><span>SH</span><b>SUMITRA<br />HOTEL</b></Link><nav>{navigation.map(([id, Icon, label]) => <button className={tab === id ? "active" : ""} onClick={() => setTab(id)} key={id} data-testid={`admin-nav-${id}`}><Icon />{label}</button>)}</nav><Link to="/" className="view-site" data-testid="admin-view-site-link"><ExternalLink /> View website</Link></aside><main className="admin-main"><header className="admin-topbar"><div><small>Kitchen control room</small><h1 data-testid="admin-page-heading">{navigation.find((item) => item[0] === tab)[2]}</h1></div><div className="admin-user"><span data-testid="admin-user-email">{me?.email}</span><UserButton /></div></header>{tab === "dashboard" && <><div className="stats-grid"><Stat icon={ShoppingBag} label="Total orders" value={stats.total_orders} /><Stat icon={IndianRupee} label="Delivered revenue" value={money(stats.total_revenue)} /><Stat icon={ClipboardList} label="Active orders" value={stats.pending_orders} /><Stat icon={MenuIcon} label="Menu items" value={stats.total_menu_items} /></div><OrderManager compact getToken={getToken} onChange={load} /></>}{tab === "orders" && <OrderManager getToken={getToken} onChange={load} />}{tab === "menu" && <MenuManager getToken={getToken} onChange={load} />}{tab === "access" && <AccessManager getToken={getToken} />}</main></div>;
}
function Stat({ icon: Icon, label, value }) { return <article className="stat-card" data-testid={`stat-${label.toLowerCase().replaceAll(" ", "-")}`}><Icon /><span>{label}</span><strong>{value}</strong></article>; }