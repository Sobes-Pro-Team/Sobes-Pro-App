import { useState } from 'react'
import { ApiKeysPanel } from '../features/profile/ApiKeysPanel'
import { LeagueSettings } from '../features/profile/LeagueSettings'
import { ProfileHome } from '../features/profile/ProfileHome'
import { ProfileLogin } from '../features/profile/ProfileLogin'
import { ProfilePlaceholder } from '../features/profile/ProfilePlaceholder'
import type { ProfileUser } from '../features/profile/types'

type Props = {
	user: ProfileUser | null
	demo?: boolean
	onLogout: () => void
}

type ProfileView = 'home' | 'settings' | 'about' | 'keys' | 'league'

export function ProfilePage({ user, demo = false, onLogout }: Props) {
	const [view, setView] = useState<ProfileView>('home')

	if (!user) {
		return <ProfileLogin />
	}

	const back = () => setView('home')

	if (view === 'settings') {
		return <ProfilePlaceholder title="Настройки" onBack={back} />
	}

	if (view === 'about') {
		return <ProfilePlaceholder title="About" onBack={back} />
	}

	if (view === 'keys') {
		return <ApiKeysPanel onBack={back} />
	}

	if (view === 'league') {
		return <LeagueSettings onBack={back} />
	}

	return (
		<ProfileHome
			user={user}
			isDemo={demo}
			onOpenSettings={() => setView('settings')}
			onOpenAbout={() => setView('about')}
			onOpenKeys={() => setView('keys')}
			onOpenLeague={() => setView('league')}
			onLogout={() => {
				setView('home')
				onLogout()
			}}
		/>
	)
}
