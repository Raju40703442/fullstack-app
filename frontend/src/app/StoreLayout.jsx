import Icon from "../shared/components/Icon.jsx";

const navigation = [
  { name: "Catalog", icon: "grid" },
  { name: "Orders", icon: "box" },
  { name: "Inventory", icon: "refresh" },
  { name: "Payments", icon: "card" },
];

export default function StoreLayout({
  view,
  onNavigate,
  onOpenCart,
  cartCount,
  orderCount,
  onRefresh,
  error,
  success,
  onDismissError,
  onDismissSuccess,
  children,
}) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#" onClick={(event) => { event.preventDefault(); onNavigate("Catalog"); }}>
          <span className="brand-mark">s.</span><span>shopeasy<span className="brand-dot">.</span></span>
        </a>
        <div className="store-label">YOUR STORE</div>
        <nav className="side-nav" aria-label="Store navigation">
          {navigation.map((item) => (
            <button key={item.name} className={`nav-item ${view === item.name ? "active" : ""}`} onClick={() => onNavigate(item.name)}>
              <Icon name={item.icon} size={18} /><span>{item.name}</span>
              {item.name === "Orders" && orderCount > 0 && <span className="nav-count">{orderCount}</span>}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="health-card">
            <span className="health-indicator" />
            <div><strong>All systems healthy</strong><small>Store services operational</small></div>
          </div>
          <div className="profile"><div className="avatar">S</div><div><strong>ShopEasy Store</strong><small>Store admin</small></div><span className="profile-menu">···</span></div>
        </div>
      </aside>
      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumbs"><span>Store</span><span className="crumb-slash">/</span><strong>{view}</strong></div>
          <div className="top-actions">
            <button className="icon-button refresh-button" title="Refresh store data" onClick={onRefresh}><Icon name="refresh" size={17} /></button>
            <span className="top-divider" />
            <button className="cart-button" onClick={onOpenCart} aria-label={`Open cart, ${cartCount} items`}>
              <Icon name="bag" size={18} /><span>Bag</span><span className="cart-count">{cartCount}</span>
            </button>
          </div>
        </header>
        <div className="page-content">
          {error && <div className="alert error-alert" role="alert"><span>{error}</span><button onClick={onDismissError} aria-label="Dismiss error"><Icon name="close" size={16} /></button></div>}
          {success && <div className="alert success-alert" role="status"><Icon name="check" size={17} /><span>{success}</span><button onClick={onDismissSuccess} aria-label="Dismiss message"><Icon name="close" size={16} /></button></div>}
          {children}
        </div>
        <footer className="footer"><span>ShopEasy <span className="footer-dot">•</span> Made for the everyday</span><span>Thoughtful goods, delivered simply.</span></footer>
      </main>
    </div>
  );
}
