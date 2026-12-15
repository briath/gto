import { shortKbId } from "../utils/kbLinks";

export interface KbBreadcrumbItem {
  label: string;
  href?: string;
  title?: string;
  shorten?: boolean;
}

export function KbBreadcrumbs({ items }: { items: KbBreadcrumbItem[] }) {
  return (
    <nav className="kb-breadcrumbs" aria-label="Knowledge base breadcrumbs">
      {items.map((item, index) => {
        const isLast = index === items.length - 1;
        const label = item.shorten ? shortKbId(item.label) : item.label;
        return (
          <span className="kb-breadcrumb-item" key={`${item.label}-${index}`}>
            {item.href && !isLast ? (
              <a className="kb-breadcrumb-link" href={item.href} title={item.title ?? item.label}>
                {label}
              </a>
            ) : (
              <span className="kb-breadcrumb-current" title={item.title ?? item.label}>
                {label}
              </span>
            )}
            {!isLast && <span className="kb-breadcrumb-separator">/</span>}
          </span>
        );
      })}
    </nav>
  );
}
