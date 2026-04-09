export default function ProductsOverview({ apiStatus }) {
  return (
    <section className="panel feature-overview">
      <div className="panel-heading">
        <h2>Products Feature Example</h2>
        <span className="mini-badge">Feature: products</span>
      </div>

      <p className="feature-copy">
        In this sample structure, the `products` feature owns its own pages, services, and
        feature-specific components while still reusing shared UI and utilities.
      </p>

      <div className="feature-overview__grid">
        <article className="feature-overview__card">
          <h3>Backend status</h3>
          <p>{apiStatus}</p>
        </article>
        <article className="feature-overview__card">
          <h3>Current product page</h3>
          <p>The resume analyzer dashboard is exposed as the feature home page.</p>
        </article>
        <article className="feature-overview__card">
          <h3>Why this scales</h3>
          <p>New features can add pages, hooks, and services without growing a flat `src/`.</p>
        </article>
      </div>
    </section>
  );
}
