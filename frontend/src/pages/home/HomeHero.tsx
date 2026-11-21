import type { Product } from "../../api/types";
import { Price } from "../../components/Price/Price";
import { ProductImage } from "../../components/ProductImage/ProductImage";
import { displayBrand } from "../../lib/format";
import "./HomeHero.css";

const RAIL_SIZE = 3;

interface HomeHeroProps {
  /** The current top picks; undefined while they load */
  picks: Product[] | undefined;
}

/**
 * Opening band of the store: what this store is, and the top three picks hanging on a rail.
 * The rail is the store's signature: picks hang like garments, with a gold thread for the rail.
 */
export function HomeHero({ picks }: HomeHeroProps) {
  const railItems = picks?.slice(0, RAIL_SIZE);

  return (
    <section className="home-hero" aria-labelledby="hero-title">
      <div className="home-hero__inner page-column">
        <div className="home-hero__copy">
          <h1 id="hero-title" className="home-hero__title">
            A clothing store that explains its picks
          </h1>
          <p className="home-hero__lede">
            Every shelf is chosen live by a recommender trained on real Amazon fashion purchases. Switch shopper in
            the top bar and the picks change with them.
          </p>
          <div className="home-hero__actions">
            <a className="button button--light" href="#picks">
              Browse the picks
            </a>
            <a className="button button--ghost-light" href="#catalog">
              See the whole catalog
            </a>
          </div>
        </div>

        <div className="home-hero__rail" aria-hidden={!railItems}>
          <div className="rail__bar" />
          <ul className="rail__items">
            {Array.from({ length: RAIL_SIZE }, (_, i) => {
              const product = railItems?.[i];
              return (
                <li key={product?.item_id ?? i} className="rail__item">
                  <span className="rail__string" />
                  <div className="rail__card">
                    {product ? (
                      <ProductImage
                        key={product.image_url}
                        src={product.image_url}
                        brand={product.brand}
                        alt={product.title}
                      />
                    ) : (
                      <div className="rail__placeholder" />
                    )}
                    <div className="rail__meta">
                      <p className="rail__brand">{product ? displayBrand(product.brand) : " "}</p>
                      {product && (
                        <Price className="rail__price" amount={product.price} estimated={product.price_is_estimated} />
                      )}
                    </div>
                  </div>
                </li>
              );
            })}
          </ul>
        </div>
      </div>
    </section>
  );
}
