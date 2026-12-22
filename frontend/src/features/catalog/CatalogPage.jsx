import Icon from "../../shared/components/Icon.jsx";
import ProductArt from "../../shared/components/ProductArt.jsx";
import { formatMoney } from "../../shared/utils/format.js";

const categories = ["All", "Clothing", "Home", "Accessories", "Footwear"];

export default function CatalogPage({ products, category, setCategory, query, setQuery, onAdd, cart, loading }) {
  return <>
    <section className="hero">
      <div className="hero-copy"><span className="eyebrow">THE GOOD THINGS EDIT</span><h1>Everyday,<br /><em>made better.</em></h1>
        <p>Thoughtful pieces for the spaces you live in and the life you make.</p>
        <a href="#shop" className="hero-link">Find your everyday <Icon name="arrow" size={17} /></a>
      </div>
      <div className="hero-art" aria-hidden="true"><div className="hero-sun" /><div className="hero-vase vase-one" /><div className="hero-vase vase-two" /><div className="hero-stem stem-one" /><div className="hero-stem stem-two" /><span className="hero-edition">OBJECTS FOR<br />SLOWER LIVING</span></div>
      <div className="hero-number">01 <span>/ 04</span></div>
    </section>
    <section className="catalog-section" id="shop">
      <div className="section-heading"><div><div className="eyebrow">A LITTLE SOMETHING</div><h2>Shop the collection</h2></div>
        <div className="search-wrap"><Icon name="search" size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Find your thing" aria-label="Search products" /></div>
      </div>
      <div className="filter-row">
        <div className="category-filters" aria-label="Filter products by category">{categories.map((item) => <button key={item} className={category === item ? "filter-chip selected" : "filter-chip"} onClick={() => setCategory(item)}>{item}</button>)}</div>
        <span className="product-count">{products.length} lovely things</span>
      </div>
      {loading ? <div className="loading-state">Setting the shelves…</div> : products.length === 0 ? <div className="empty-state">Nothing here just yet. Try another search.</div> :
        <div className="product-grid">{products.map((product, index) => <article className="product-card" key={product.id}>
          <div className="product-image"><ProductArt product={product} index={index} />
            {product.stock <= 5 && <span className="stock-tag">Only {product.stock} left</span>}
            <button className={`add-button ${cart[product.id] ? "has-item" : ""}`} onClick={() => onAdd(product, 1)} disabled={product.stock === 0 || (cart[product.id] || 0) >= product.stock} aria-label={`Add ${product.name} to bag`}><Icon name={cart[product.id] ? "check" : "plus"} size={18} /></button>
          </div>
          <div className="product-info"><div><span className="product-category">{product.category}</span><h3>{product.name}</h3></div><strong>{formatMoney(product.price_cents)}</strong></div>
          <p className="product-description">{product.description}</p>
        </article>)}</div>}
    </section>
    <section className="promise-strip"><span>01 <strong>Made to last</strong></span><i /><span>02 <strong>Thoughtfully sourced</strong></span><i /><span>03 <strong>Easy, always</strong></span></section>
  </>;
}
