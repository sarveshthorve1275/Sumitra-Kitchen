import { useState } from "react";
import { Check, Search } from "lucide-react";
import { api, errorMessage, money } from "@/lib/api";
const steps = ["Pending", "Confirmed", "Preparing", "Out for Delivery", "Delivered"];

export default function TrackOrderPage() {
  const [form, setForm] = useState({ order_number: "", mobile: "" });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const submit = async (event) => {
    event.preventDefault(); setError(""); setResult(null);
    try { setResult((await api.get("/orders/status", { params: form })).data); }
    catch (requestError) { setError(errorMessage(requestError, "Order not found")); }
  };
  const currentStep = result ? steps.indexOf(result.status) : -1;
  return <section className="track-page"><div className="track-intro"><p className="section-kicker">Live kitchen updates</p><h1 data-testid="track-title">Track your order</h1><p>Enter the details from your order confirmation.</p><form onSubmit={submit} data-testid="track-form"><label>Order number<input required minLength="8" value={form.order_number} onChange={(e) => setForm({ ...form, order_number: e.target.value })} placeholder="SUM-..." data-testid="track-order-number-input" /></label><label>Mobile number<input required inputMode="numeric" pattern="[0-9]{10}" value={form.mobile} onChange={(e) => setForm({ ...form, mobile: e.target.value })} placeholder="10-digit mobile" data-testid="track-mobile-input" /></label><button className="primary-button" data-testid="track-submit-button"><Search /> Find order</button></form>{error && <p className="form-error" data-testid="track-error">{error}</p>}</div>{result && <div className="status-panel" data-testid="order-status-result"><div className="status-header"><span>Order {result.order_number}</span><b data-testid="current-order-status">{result.status}</b></div>{result.status === "Cancelled" ? <div className="cancelled-status" data-testid="cancelled-status">This order has been cancelled.</div> : <div className="status-steps">{steps.map((step, index) => <div className={index <= currentStep ? "done" : ""} key={step} data-testid={`status-step-${step.toLowerCase().replaceAll(" ", "-")}`}><i>{index <= currentStep ? <Check /> : index + 1}</i><span>{step}</span></div>)}</div>}<div className="track-total"><span>{result.items.reduce((sum, item) => sum + item.quantity, 0)} items</span><b data-testid="tracked-order-total">{money(result.total)}</b></div></div>}</section>;
}