import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Banknote, LockKeyhole } from "lucide-react";
import { toast } from "sonner";
import { useCart } from "@/context/CartContext";
import { api, errorMessage, money } from "@/lib/api";

export default function CheckoutPage() {
  const { items, total, clear } = useCart();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", mobile: "", address: "" });
  const [busy, setBusy] = useState(false);
  const change = (event) => setForm({ ...form, [event.target.name]: event.target.value });
  const submit = async (event) => {
    event.preventDefault();
    if (!items.length) return navigate("/menu");
    setBusy(true);
    try {
      const { data } = await api.post("/orders", { customer: form, items: items.map((item) => ({ menu_id: item.id, quantity: item.quantity })), payment_method: "Cash on Delivery" });
      clear();
      navigate(`/order-success/${data.order_number}`, { state: { order: data } });
    } catch (error) {
      toast.error(errorMessage(error, "Could not place order"));
    } finally { setBusy(false); }
  };
  return <section className="checkout-page"><div className="checkout-form"><p className="section-kicker">Almost there</p><h1 data-testid="checkout-title">Delivery details</h1><form onSubmit={submit} data-testid="checkout-form"><label>Full name<input required minLength="2" name="name" value={form.name} onChange={change} placeholder="Your name" data-testid="checkout-name-input" /></label><label>Mobile number<input required pattern="[0-9]{10}" inputMode="numeric" name="mobile" value={form.mobile} onChange={change} placeholder="10-digit mobile number" data-testid="checkout-mobile-input" /></label><label>Delivery address<textarea required minLength="10" name="address" value={form.address} onChange={change} placeholder="House, street, landmark, Karjat" data-testid="checkout-address-input" /></label><div className="payment-choice" data-testid="payment-method"><Banknote /><span><b>Cash on Delivery</b><small>Pay when your food arrives</small></span><i>✓</i></div><button disabled={busy} className="primary-button full" data-testid="place-order-button">{busy ? "Placing order…" : `Place Order • ${money(total)}`}</button><p className="secure-note"><LockKeyhole /> Your order details are securely stored.</p></form></div><aside className="checkout-summary" data-testid="checkout-summary"><h2>In your order</h2>{items.map((item) => <div key={item.id} data-testid={`checkout-item-${item.id}`}><span>{item.quantity} × {item.name}</span><b>{money(item.price * item.quantity)}</b></div>)}<hr /><div><strong>Total</strong><strong data-testid="checkout-total">{money(total)}</strong></div></aside></section>;
}