import { useEffect, useState } from "react";
import { AuthProvider } from "./auth/AuthContext";
import { useAuth } from "./auth/useAuth";
import { BottomNav } from "./components/BottomNav";
import { TopBar } from "./components/TopBar";
import { AccessBanner } from "./components/AccessBanner";
import { config, type PageId } from "./config";
import { InterviewPage } from "./pages/InterviewPage";
import { ProfilePage } from "./pages/ProfilePage";
import { ProfileLogin } from "./features/profile/ProfileLogin";
import type { ProfileUser } from "./features/profile/types";
import { ConsentPage } from "./pages/ConsentPage";
import { OnboardingPage } from "./pages/OnboardingPage";
import { RatingPage } from "./pages/RatingPage";
import { ResetPasswordPage } from "./pages/ResetPasswordPage";
import { ResumePage } from "./pages/ResumePage";
import { TestsPage } from "./pages/TestsPage";
import { VoiceProvider } from "./speech/VoiceContext";

function initialNotice(): string {
  const params = new URLSearchParams(window.location.search);
  if (params.get("email_verified") === "1") return "Email подтверждён.";
  if (params.get("email_verified") === "0") {
    return "Не удалось подтвердить email: ссылка недействительна или истекла. Запросите новое письмо в настройках профиля.";
  }
  if (params.has("auth_error")) {
    return "Не удалось войти через Telegram. Попробуйте ещё раз.";
  }
  return "";
}

function AppInner() {
  const { user, status, logout } = useAuth();
  const demo = Boolean(user?.profile?.demo);
  const [page, setPage] = useState<PageId>(config.app.defaultPage);
  const [isSideMenuOpen, setIsSideMenuOpen] = useState(false);
  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [activeResumeCheckId, setActiveResumeCheckId] = useState<string | null>(
    null,
  );
  const [newChatNonce, setNewChatNonce] = useState(0);
  const [newResumeNonce, setNewResumeNonce] = useState(0);
  const [notice, setNotice] = useState(initialNotice);
  const isResetRoute =
    window.location.pathname.replace(/\/+$/, "") === "/reset-password";

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.has("email_verified") || params.has("auth_error")) {
      params.delete("email_verified");
      params.delete("auth_error");
      const query = params.toString();
      window.history.replaceState(
        {},
        "",
        `${window.location.pathname}${query ? `?${query}` : ""}`,
      );
    }
  }, []);

  if (isResetRoute) {
    return <ResetPasswordPage />;
  }

  const handleChatSelect = (id: string) => {
    setActiveChatId(id);
    setIsSideMenuOpen(false);
  };

  const handleNewChat = () => {
    setActiveChatId(null);
    setNewChatNonce((value) => value + 1);
    setIsSideMenuOpen(false);
  };

  const handleResumeSelect = (id: string) => {
    setActiveResumeCheckId(id);
    setIsSideMenuOpen(false);
  };

  const handleNewResume = () => {
    setActiveResumeCheckId(null);
    setNewResumeNonce((value) => value + 1);
    setIsSideMenuOpen(false);
  };

  if (status === "loading") {
    return (
      <div className="grid h-full place-items-center bg-bg text-muted">
        Загрузка…
      </div>
    );
  }

  if (!user) {
    return (
      <div className="h-full bg-bg">
        <ProfileLogin notice={notice} />
      </div>
    );
  }

  if (!demo && !user.consent_accepted) {
    return <ConsentPage />;
  }

  if (user.profile.onboarded !== true) {
    return <OnboardingPage />;
  }

  const profileUser: ProfileUser | null = user
    ? {
        name:
          user.display_name ||
          user.identities[0]?.username ||
          user.identities[0]?.display_name ||
          "Пользователь",
        avatarUrl: user.avatar_url || user.identities[0]?.avatar_url || "",
        direction:
          typeof user.profile.direction === "string"
            ? user.profile.direction
            : "",
        grade:
          typeof user.profile.grade === "string" ? user.profile.grade : "",
      }
    : null;

  const pages = config.app.pages;
  const activePage: PageId = page;
  const title =
    config.app.pages.find((p) => p.id === activePage)?.title ?? "Приложение";
  const isProfile = activePage === "profile";
  const isBare = activePage === "tests" || activePage === "rating";
  const gridRows =
    isProfile || isBare
      ? "grid-rows-[1fr]"
      : "grid-rows-[var(--spacing-topbar)_1fr]";

  return (
    <VoiceProvider>
      <div
        className={`grid h-[100dvh] ${gridRows} overflow-hidden bg-bg font-sans text-ink`}>
        {!isProfile && !isBare ? (
          <TopBar
            title={title}
            page={activePage}
            demo={demo}
            isSideMenuOpen={isSideMenuOpen}
            onToggleSideMenu={() => setIsSideMenuOpen(!isSideMenuOpen)}
            activeChatId={activeChatId}
            activeResumeCheckId={activeResumeCheckId}
            onChatSelect={handleChatSelect}
            onNewChat={handleNewChat}
            onResumeSelect={handleResumeSelect}
            onNewResume={handleNewResume}
          />
        ) : null}
        <main className="min-h-0 overflow-x-hidden overflow-y-auto overscroll-contain pb-[var(--spacing-nav)]">
          <AccessBanner />
          {notice ? (
            <div className="mx-auto mt-3 flex w-[calc(100%-2rem)] max-w-xl items-start gap-3 rounded-2xl bg-[#1B7F61] px-4 py-3 text-sm text-white shadow-sm">
              <span className="min-w-0 flex-1">{notice}</span>
              <button
                type="button"
                aria-label="Закрыть уведомление"
                onClick={() => setNotice("")}
                className="cursor-pointer border-0 bg-transparent p-0 text-lg leading-none text-white/80 hover:text-white"
              >
                ×
              </button>
            </div>
          ) : null}
          {activePage === "tests" ? <TestsPage /> : null}
          {activePage === "resume" ? (
            <ResumePage
              key={`${activeResumeCheckId ?? "new-resume"}-${newResumeNonce}`}
              checkId={activeResumeCheckId}
            />
          ) : null}
          {activePage === "interview" ? (
            <InterviewPage
              key={`${activeChatId ?? "new"}-${newChatNonce}`}
              chatId={activeChatId}
            />
          ) : null}
          {activePage === "rating" ? (
            <RatingPage onGoTests={() => setPage("tests")} />
          ) : null}
          {isProfile && profileUser ? (
            <ProfilePage
              user={profileUser}
              demo={demo}
              onGoRating={() => setPage("rating")}
              onLogout={() => void logout()}
            />
          ) : null}
        </main>
        <BottomNav active={activePage} onChange={setPage} pages={pages} />
      </div>
    </VoiceProvider>
  );
}

function App() {
  return (
    <AuthProvider>
      <AppInner />
    </AuthProvider>
  );
}

export default App;
