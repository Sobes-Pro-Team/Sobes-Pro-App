import { useState } from 'react'
import { AboutPage } from '../features/profile/AboutPage'
import { ApiKeysPanel } from '../features/profile/ApiKeysPanel'
import { LeagueSettings } from '../features/profile/LeagueSettings'
import { ProfileHome } from '../features/profile/ProfileHome'
import { ProfileLogin } from '../features/profile/ProfileLogin'
import { ProfileSettings } from '../features/profile/ProfileSettings'
import { ProPlaceholder } from '../features/profile/ProPlaceholder'
import type { ProfileUser } from '../features/profile/types'

type Props = {
	user: ProfileUser | null
	demo?: boolean
	onGoRating: () => void
	onLogout: () => void
}

type ProfileView = 'home' | 'settings' | 'about' | 'keys' | 'league' | 'pro'

export function ProfilePage({ user, demo = false, onGoRating, onLogout }: Props) {
	const [view, setView] = useState<ProfileView>('home')

	if (!user) {
		return <ProfileLogin />
	}

	const back = () => setView('home')

	if (view === 'settings') {
		return <ProfileSettings onBack={back} />
	}

	if (view === 'about') {
		return <AboutPage onBack={back} />
	}

	if (view === 'keys') {
		return <ApiKeysPanel onBack={back} />
	}

	if (view === 'league') {
		return <LeagueSettings onBack={back} />
	}

	if (view === 'pro') {
		return <ProPlaceholder onBack={back} />
	}

	return (
		<ProfileHome
			user={user}
			isDemo={demo}
			onOpenSettings={() => setView('settings')}
			onOpenAbout={() => setView('about')}
			onOpenKeys={() => setView('keys')}
			onOpenLeague={() => setView('league')}
			onOpenPro={() => setView('pro')}
			onGoRating={onGoRating}
			onLogout={() => {
				setView('home')
				onLogout()
			}}
		/>
	)
}
