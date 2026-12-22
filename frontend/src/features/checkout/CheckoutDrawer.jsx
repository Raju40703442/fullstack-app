import Icon from "../../shared/components/Icon.jsx";
import ProductArt from "../../shared/components/ProductArt.jsx";
import { formatMoney } from "../../shared/utils/format.js";

export default function CheckoutDrawer({
  items,
  total,
  customer,
  busy,
  onCustomerChange,
  onQuantityChange,
  onClose,
  onSubmit,
}) {
  return (
    <div className="modal-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose();
    }}>
      <section className="checkout-modal" role="dialog" aria-modal="true" aria-labelledby="checkout-title">
        <div className="modal-heading">
          <div><div className="eyebrow">YOUR BAG</div><h2 id="checkout-title">A good choice.</h2></div>
          <button className="icon-button" onClick={onClose} aria-label="Close checkout"><Icon name="close" /></button>
        </div>
        {items.length === 0 ? (
          <div className="empty-cart">
            <div className="empty-icon"><Icon name="bag" size={24} /></div>
            <h3>Your bag is taking a breather.</h3>
            <p>Find something lovely in the catalog.</p>
            <button className="button button-dark" onClick={onClose}>Explore the catalog</button>
          </div>
        ) : <>
          <div className="cart-lines">{items.map((item, index) => (
            <div className="cart-line" key={item.id}>
              <ProductArt product={item} index={index} />
              <div className="cart-product">
                <strong>{item.name}</strong>
                <span>{formatMoney(item.price_cents)}</span>
                <div className="quantity-control">
                  <button onClick={() => onQuantityChange(item, -1)} aria-label={`Remove one ${item.name}`}><Icon name="minus" size={13} /></button>
                  <span>{item.quantity}</span>
                  <button onClick={() => onQuantityChange(item, 1)} aria-label={`Add one ${item.name}`}><Icon name="plus" size={13} /></button>
                </div>
              </div>
              <strong className="line-total">{formatMoney(item.price_cents * item.quantity)}</strong>
            </div>
          ))}</div>
          <div className="subtotal-row"><span>Subtotal</span><strong>{formatMoney(total)}</strong></div>
          <p className="shipping-note">Shipping and taxes calculated at checkout.</p>
          <form className="checkout-form" onSubmit={onSubmit}>
            <label>Your name<input required minLength="2" value={customer.name} onChange={(event) => onCustomerChange({ ...customer, name: event.target.value })} placeholder="Alex Morgan" /></label>
            <label>Email address<input required type="email" value={customer.email} onChange={(event) => onCustomerChange({ ...customer, email: event.target.value })} placeholder="alex@example.com" /></label>
            <label>Payment method<select value={customer.payment} onChange={(event) => onCustomerChange({ ...customer, payment: event.target.value })}>
              <option value="card">Credit or debit card</option>
              <option value="paypal">PayPal</option>
              <option value="cash_on_delivery">Cash on delivery</option>
            </select></label>
            <div className="demo-payment-note">Demo checkout only — no card details are collected.</div>
            <button className="button button-dark checkout-submit" disabled={busy}>
              {busy ? "Placing your order…" : <>Place order <span>{formatMoney(total)}</span></>}
            </button>
          </form>
        </>}
      </section>
    </div>
  );
}
