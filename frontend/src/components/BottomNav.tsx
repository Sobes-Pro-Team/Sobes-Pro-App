import type { PageId } from "../config";
import { NavIcon } from "./NavIcon";

type NavPage = { id: PageId; title: string };

type Props = {
  active: PageId;
  onChange: (id: PageId) => void;
  pages: readonly NavPage[];
};

export function BottomNav({ active, onChange, pages }: Props) {
  const columns =
    pages.length === 3
      ? "sm:grid-cols-3"
      : pages.length === 5
        ? "sm:grid-cols-5"
        : "sm:grid-cols-4";

  return (
    <nav
      className="fixed inset-x-0 bottom-0 z-40 border-t border-[#F0EDE7] bg-white px-2 pt-1.5 pb-[max(0.5rem,env(safe-area-inset-bottom))] shadow-[0_-2px_12px_rgba(26,26,26,0.04)]"
      aria-label="Навигация">
      <div
        className={`mx-auto flex w-full max-w-md items-stretch justify-around sm:grid ${columns} sm:max-w-none`}>
        {pages.map((page) => {
          const isActive = active === page.id;

          return (
            <button
              key={page.id}
              type="button"
              onClick={() => onChange(page.id)}
              aria-current={isActive ? "page" : undefined}
              className={`
                flex min-w-0 flex-1 basis-0 cursor-pointer flex-col items-center justify-center gap-1
                rounded-xl border-0 px-1 py-1.5 font-sans text-[0.65rem] transition-colors
                sm:flex-row sm:gap-2 sm:px-2 sm:text-sm
                ${
                  isActive
                    ? "font-semibold text-[#1B7F61]"
                    : "text-[#8A8A8A] hover:text-[#5F5854]"
                }
              `}>
              <NavIcon page={page.id} />
              <span className="w-full truncate text-center sm:w-auto">
                {page.title}
              </span>
            </button>
          );
        })}
      </div>
    </nav>
  );
}
