const art = {
  "linen-shirt": <><path d="m40 40 22-12 13 9 13-9 22 12-10 22-12-5v42H62V57l-12 5-10-22Z" /><path d="m62 28 13 16 13-16M75 44v16" /></>,
  "arc-lamp": <><path d="M57 92h37M67 92l8-18M75 74 64 43l25-13 12 25-26 12M90 30l8-8" /><path d="m58 43 29-15" /></>,
  "ceramic-set": <><path d="M43 42h27v34a13 13 0 0 1-27 0V42ZM70 49h7a9 9 0 0 1 0 18h-7" /><path d="M83 51h23v28a11 11 0 0 1-23 0V51ZM106 56h5a8 8 0 0 1 0 16h-5" /><path d="M47 36h19M87 45h15" /></>,
  "weekender-bag": <><path d="M39 48h72l-6 45H45l-6-45Z" /><path d="M58 48v-9a17 17 0 0 1 34 0v9M39 59h72M57 59v9M93 59v9" /></>,
  "daily-sneaker": <><path d="M39 70c12 0 17-17 25-29l12 20 24 9c8 3 12 8 12 15v7H39V70Z" /><path d="m67 47 11 9M62 57l11 8M51 88h59M79 71l18 6" /></>,
  "glass-bottle": <><path d="M67 27h16v13l7 8v42a7 7 0 0 1-7 7H60a7 7 0 0 1-7-7V48l7-8V27h7Z" /><path d="M60 27h29M53 62h37M66 54h10" /></>,
};

export default function ProductArt({ product, index = 0 }) {
  return (
    <div className={`product-art art-${index % 6}`} aria-hidden="true">
      <span className="art-glow" />
      <svg viewBox="0 0 150 120" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">{art[product.id]}</svg>
      <span className="art-caption">{product.color}</span>
    </div>
  );
}
