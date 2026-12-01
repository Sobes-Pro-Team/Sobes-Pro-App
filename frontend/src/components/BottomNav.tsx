import type { PageId } from "../config";
import { publicUrl } from "../config";

const icons: Record<string, { active: string; inactive: string }> = {
  tests: {
    active: publicUrl("icons/tests-active.png"),
    inactive: publicUrl("icons/tests-inactive.png"),
  },
  resume: {
    active: publicUrl("icons/resume-active.png"),
    inactive: publicUrl("icons/resume-inactive.png"),
  },
  interview: {
    active: publicUrl("icons/interview-active.png"),
    inactive: publicUrl("icons/interview-inactive.png"),
  },
  rating: {
    active: publicUrl("icons/rating-active.png"),
    inactive: publicUrl("icons/rating-inactive.png"),
  },
  profile: {
    active: publicUrl("icons/profile-active.png"),
    inactive: publicUrl("icons/profile-inactive.png"),
  },
};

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
      className={`
        relative flex items-center justify-around w-full max-w-md mx-auto bg-[#f5f3ef] px-3 py-2 rounded-t-3xl shadow-lg border-t border-line
        sm:grid ${columns} sm:max-w-none sm:mx-0 sm:rounded-none sm:px-2 sm:py-2 sm:shadow-none
      `}
      aria-label="Навигация">
      {pages.map((page) => {
        const isActive = active === page.id;
        const pageIcons = icons[page.id] || { active: "", inactive: "" };

        return (
          <button
            key={page.id}
            type="button"
            onClick={() => onChange(page.id)}
            className={`
              relative flex flex-1 min-w-0 basis-0 flex-col sm:flex-row items-center justify-center gap-1 sm:gap-2
              py-2 px-1 sm:px-2 rounded-2xl transition-all duration-200 border-0 font-sans text-[0.65rem] sm:text-sm cursor-pointer
              ${
                isActive ?
                  "bg-white sm:bg-bg-panel font-semibold text-[#ff5722] sm:text-ink shadow-sm"
                : "bg-transparent text-gray-500 hover:text-gray-800 hover:bg-black/5"
              }
            `}>
            <img
              src={isActive ? pageIcons.active : pageIcons.inactive}
              alt={page.title}
              className="w-5 h-5 sm:w-5 sm:h-5 object-contain transition-transform"
            />

            <span className="w-full truncate text-center sm:w-auto">{page.title}</span>
          </button>
        );
      })}
    </nav>
  );
}
