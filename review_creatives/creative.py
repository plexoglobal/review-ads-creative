from __future__ import annotations

import html

from .models import BrandIdentity, Creative, ProductPage, Review
from .utils import clamp_text, readable_text_color


class BrandDesigner:
    def build(self, product: ProductPage) -> BrandIdentity:
        primary = product.colors[0] if product.colors else "#111827"
        secondary = product.colors[1] if len(product.colors) > 1 else "#f3f4f6"
        accent = product.colors[2] if len(product.colors) > 2 else "#16a34a"
        text = readable_text_color(primary)
        return BrandIdentity(
            primary_color=primary,
            secondary_color=secondary,
            accent_color=accent,
            text_color=text,
            background_color="#ffffff",
            logo_url=product.logo_url,
        )


class CreativeProducer:
    def produce(
        self, product: ProductPage, brand: BrandIdentity, reviews: list[Review]
    ) -> list[Creative]:
        return [
            self._build_creative(index + 1, product, brand, review)
            for index, review in enumerate(reviews)
        ]

    def _build_creative(
        self, index: int, product: ProductPage, brand: BrandIdentity, review: Review
    ) -> Creative:
        angle = review.angle or "Prova social direta"
        headline = self._headline_for(angle)
        body = self._body_for(angle, product.product_name)
        proof = clamp_text(review.text, 150)
        cta = self._cta_for(angle)
        html_doc = self._render_html(product, brand, review, headline, body, proof, cta)
        return Creative(
            slug=f"creative-{index}",
            angle=angle,
            headline=headline,
            body=body,
            proof=proof,
            cta=cta,
            review=review,
            html=html_doc,
        )

    def _headline_for(self, angle: str) -> str:
        headlines = {
            "Prova de qualidade": "Qualidade que aparece no primeiro uso",
            "Resultado na pratica": "Quem comprou sentiu a diferenca",
            "Compra sem arrependimento": "A compra que vira recomendacao",
            "Entrega e experiencia": "Da entrega ao uso, uma experiencia completa",
            "Presente certeiro": "Um presente que acerta em cheio",
        }
        return headlines.get(angle, "Clientes reais. Resultado real.")

    def _body_for(self, angle: str, product_name: str) -> str:
        product = clamp_text(product_name, 48)
        bodies = {
            "Prova de qualidade": f"{product} validado por quem ja recebeu em casa.",
            "Resultado na pratica": f"{product} com prova de uso na voz do cliente.",
            "Compra sem arrependimento": f"{product} visto por quem comprou e recomenda.",
            "Entrega e experiencia": f"{product} com experiencia de compra aprovada.",
            "Presente certeiro": f"{product} para transformar intencao em acerto.",
        }
        return bodies.get(angle, f"{product} com prova social extraida de reviews reais.")

    def _cta_for(self, angle: str) -> str:
        if angle == "Presente certeiro":
            return "Comprar para presentear"
        if angle == "Resultado na pratica":
            return "Ver resultados"
        return "Comprar agora"

    def _render_html(
        self,
        product: ProductPage,
        brand: BrandIdentity,
        review: Review,
        headline: str,
        body: str,
        proof: str,
        cta: str,
    ) -> str:
        product_image = html.escape(product.product_image or "")
        logo = html.escape(brand.logo_url or "")
        author = html.escape(review.author or "Cliente verificado")
        rating = "★★★★★" if not review.rating else "★" * min(5, max(1, round(review.rating)))

        logo_html = (
            f'<img class="logo" src="{logo}" alt="Logo da marca">'
            if logo
            else '<div class="logo-mark">AD</div>'
        )
        image_html = (
            f'<img class="product" src="{product_image}" alt="{html.escape(product.product_name)}">'
            if product_image
            else '<div class="product placeholder">Produto</div>'
        )

        return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(headline)}</title>
  <style>
    :root {{
      --primary: {brand.primary_color};
      --secondary: {brand.secondary_color};
      --accent: {brand.accent_color};
      --text-on-primary: {brand.text_color};
      --ink: #111827;
      --paper: #ffffff;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      background: #e5e7eb;
      font-family: Inter, Arial, sans-serif;
      color: var(--ink);
    }}
    .ad {{
      width: min(100vw, 1080px);
      aspect-ratio: 1 / 1;
      position: relative;
      overflow: hidden;
      background: var(--paper);
      display: grid;
      grid-template-columns: 1fr 0.88fr;
    }}
    .visual {{
      position: relative;
      display: grid;
      place-items: center;
      padding: 72px;
      background: linear-gradient(145deg, color-mix(in srgb, var(--secondary) 38%, white), white 62%);
    }}
    .visual::before {{
      content: "";
      position: absolute;
      inset: 70px;
      border: 2px solid color-mix(in srgb, var(--primary) 18%, transparent);
    }}
    .product {{
      max-width: 82%;
      max-height: 78%;
      object-fit: contain;
      filter: drop-shadow(0 28px 30px rgba(17, 24, 39, 0.18));
      z-index: 1;
    }}
    .placeholder {{
      width: 62%;
      aspect-ratio: 1;
      display: grid;
      place-items: center;
      border: 2px solid #d1d5db;
      color: #6b7280;
      font-size: 34px;
    }}
    .copy {{
      background: var(--primary);
      color: var(--text-on-primary);
      padding: 58px 54px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 28px;
    }}
    .brand-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
      min-height: 48px;
    }}
    .logo {{
      max-width: 128px;
      max-height: 42px;
      object-fit: contain;
      background: rgba(255, 255, 255, 0.82);
      padding: 8px 10px;
    }}
    .logo-mark {{
      width: 46px;
      height: 46px;
      display: grid;
      place-items: center;
      background: var(--accent);
      color: #ffffff;
      font-weight: 800;
      letter-spacing: 0;
    }}
    .angle {{
      font-size: 21px;
      font-weight: 800;
      color: color-mix(in srgb, var(--accent) 82%, white);
      text-transform: uppercase;
    }}
    h1 {{
      margin: 0;
      font-size: 58px;
      line-height: 1.02;
      letter-spacing: 0;
    }}
    .body {{
      margin: 18px 0 0;
      font-size: 25px;
      line-height: 1.28;
      opacity: 0.9;
    }}
    .quote {{
      background: rgba(255, 255, 255, 0.12);
      border-left: 8px solid var(--accent);
      padding: 24px 26px;
    }}
    .proof {{
      margin: 0 0 16px;
      font-size: 30px;
      line-height: 1.24;
      font-weight: 800;
    }}
    .meta {{
      display: flex;
      justify-content: space-between;
      gap: 16px;
      font-size: 20px;
      opacity: 0.88;
    }}
    .cta {{
      align-self: flex-start;
      background: var(--accent);
      color: #ffffff;
      font-size: 24px;
      font-weight: 900;
      padding: 20px 28px;
    }}
    @media (max-width: 760px) {{
      .ad {{
        min-height: 100vh;
        aspect-ratio: auto;
        grid-template-columns: 1fr;
      }}
      .visual {{
        min-height: 42vh;
        padding: 34px;
      }}
      .copy {{
        padding: 34px 28px;
      }}
      h1 {{
        font-size: 38px;
      }}
      .body {{
        font-size: 20px;
      }}
      .proof {{
        font-size: 23px;
      }}
      .meta {{
        font-size: 16px;
      }}
    }}
  </style>
</head>
<body>
  <main class="ad" aria-label="Criativo de anuncio">
    <section class="visual">
      {image_html}
    </section>
    <section class="copy">
      <div class="brand-row">
        {logo_html}
        <div class="angle">{html.escape(review.angle or "Review")}</div>
      </div>
      <div>
        <h1>{html.escape(headline)}</h1>
        <p class="body">{html.escape(body)}</p>
      </div>
      <div class="quote">
        <p class="proof">"{html.escape(proof)}"</p>
        <div class="meta">
          <span>{author}</span>
          <span>{html.escape(rating)}</span>
        </div>
      </div>
      <div class="cta">{html.escape(cta)}</div>
    </section>
  </main>
</body>
</html>
"""
