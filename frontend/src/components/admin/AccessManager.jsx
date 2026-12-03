import { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { api, authHeaders, errorMessage } from "@/lib/api";

export default function AccessManager({ getToken }) {
  const [data, setData] = useState({ roles: [], users: [] });
  const load = async () => { try { const headers = await authHeaders(getToken); setData((await api.get("/users", { headers })).data); } catch (error) { toast.error(errorMessage(error, "Could not load access list")); } };
  useEffect(() => { load(); }, []);
  const change = async (id, role) => { try { const headers = await authHeaders(getToken); await api.patch(`/users/${id}/role`, { role }, { headers }); toast.success("Access updated"); load(); } catch (error) { toast.error(errorMessage(error, "Could not update access")); } };
  return <section className="admin-section" data-testid="admin-access-section"><div className="admin-section-heading"><div><p>Secure access</p><h2>Admin users</h2></div><ShieldCheck /></div><div className="access-list">{data.users.map((user) => <article key={user.user_id} data-testid={`access-user-${user.user_id}`}><div className="avatar-circle">{(user.name || user.email || "U")[0].toUpperCase()}</div><div><b>{user.name || "Team member"}</b><span>{user.email}</span></div><select value={user.role} onChange={(e) => change(user.user_id, e.target.value)} data-testid={`role-select-${user.user_id}`}>{data.roles.map((role) => <option key={role}>{role}</option>)}</select></article>)}</div></section>;
}