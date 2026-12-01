import { SideMenu } from './SideMenu'
import type { PageId } from '../config'

type Props = {
	title: string
	page: PageId
	demo?: boolean
	isSideMenuOpen: boolean
	onToggleSideMenu: () => void
	activeChatId?: string | null
	activeResumeCheckId?: string | null
	onChatSelect: (id: string) => void
	onNewChat: () => void
	onResumeSelect: (id: string) => void
	onNewResume: () => void
}

export function TopBar({
	title,
	page,
	demo = false,
	isSideMenuOpen,
	onToggleSideMenu,
	activeChatId,
	activeResumeCheckId,
	onChatSelect,
	onNewChat,
	onResumeSelect,
	onNewResume,
}: Props) {
	return (
		<header className="flex items-center justify-between gap-2.5 border-b border-line bg-bg-elevated py-0 pr-3 pl-4">
			<div className="flex min-w-0 items-center gap-2">
				<h1 className="m-0 min-w-0 truncate text-[1.1rem] font-semibold">
					{title}
				</h1>
				{demo ? (
					<span className="shrink-0 rounded-full bg-[#FFF0E6] px-2 py-0.5 text-[0.65rem] font-bold tracking-wide text-[#8A4B2A]">
						ДЕМО
					</span>
				) : null}
			</div>
			<div className="flex min-w-0 items-center gap-1.5">
				<button
					type="button"
					className="grid h-10 w-10 place-content-center gap-1 rounded-xl border border-[#b6b3ad] bg-[#f5f3ef] hover:bg-[#ede9e2] transition-colors cursor-pointer shadow-sm"
					aria-label="Меню"
					onClick={onToggleSideMenu}
				>
					<span className="block h-0.5 w-4 bg-ink" />
					<span className="block h-0.5 w-4 bg-ink" />
					<span className="block h-0.5 w-4 bg-ink" />
				</button>

				<SideMenu
					isOpen={isSideMenuOpen}
					onClose={onToggleSideMenu}
					page={page}
					activeChatId={activeChatId}
					activeResumeCheckId={activeResumeCheckId}
					onChatSelect={onChatSelect}
					onNewChat={onNewChat}
					onResumeSelect={onResumeSelect}
					onNewResume={onNewResume}
				/>
			</div>
		</header>
	)
}
