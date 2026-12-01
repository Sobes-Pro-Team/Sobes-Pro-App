import { useEffect, useRef } from 'react'
import { useAuth } from '../../auth/useAuth'
import { loadGoogleIdentity } from '../../auth/google'
import { googleClientId } from '../../api/auth'
import { publicUrl } from '../../config'

export function GoogleLoginButton() {
  const containerRef = useRef<HTMLDivElement>(null)
  const { loginWithGoogle } = useAuth()
  const clientId = googleClientId()

  useEffect(() => {
    if (!clientId) return
    let cancelled = false

    void loadGoogleIdentity()
      .then(() => {
        if (cancelled || !containerRef.current || !window.google) return
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: (response) => {
            if (response.credential) {
              void loginWithGoogle(response.credential)
            }
          },
        })
        containerRef.current.innerHTML = ''
        window.google.accounts.id.renderButton(containerRef.current, {
          type: 'standard',
          shape: 'pill',
          theme: 'outline',
          size: 'large',
          text: 'signin_with',
          logo_alignment: 'left',
          locale: 'ru',
          width: 240,
        })
      })
      .catch(() => undefined)

    return () => {
      cancelled = true
    }
  }, [clientId, loginWithGoogle])

  if (!clientId) {
    return (
      <button
        type="button"
        aria-label="Войти через Google"
        title="Не задан VITE_GOOGLE_CLIENT_ID"
        className="flex w-full cursor-not-allowed items-center justify-center gap-2 rounded-full border border-[#1A1A1A] bg-white px-4 py-3 text-sm font-semibold text-ink opacity-50"
        disabled
      >
        <img
          src={publicUrl('icons/google.png')}
          alt=""
          className="h-5 w-5 object-contain"
        />
        Войти через Google
      </button>
    )
  }

  return <div ref={containerRef} className="flex justify-center" />
}
