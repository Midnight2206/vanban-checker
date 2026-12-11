"use client";

export interface OfficePage {
  number: number;
  width_mm: number;
  height_mm: number;
  png_base64: string;
}

export function WordPages({ pages }: { pages: OfficePage[] }) {
  return (
    <div className="word-desk" tabIndex={0}>
      <p className="sr-only">{pages.length} trang</p>
      {pages.map((page) => (
        <article
          key={page.number}
          id={`word-page-${page.number}`}
          className="word-sheet"
          style={{ width: `${page.width_mm}mm`, height: `${page.height_mm}mm` }}
          aria-label={`Trang ${page.number}`}
        >
          <img
            src={`data:image/png;base64,${page.png_base64}`}
            alt={`Trang ${page.number}`}
            width={Math.round(page.width_mm)}
            height={Math.round(page.height_mm)}
          />
        </article>
      ))}
    </div>
  );
}
