import { useState } from 'react'
import {
  changePassword,
  deleteAccount,
  revokeAllSessions,
} from '../../api/auth'
import { useAuth } from '../../auth/useAuth'

export function SecuritySettings() {
  const { user, logout } = useAuth()
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [repeat, setRepeat] = useState('')
  const [busy, setBusy] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [confirm, setConfirm] = useState('')
  const [password, setPassword] = useState('')

  if (!user) return null

  async function submitPassword() {
    if (next !== repeat) {
      setError('Пароли не совпадают.')
      return
    }
    setBusy('password')
    setError('')
    setMessage('')
    try {
      await changePassword(current, next)
      setCurrent('')
      setNext('')
      setRepeat('')
      setMessage('Пароль изменён. Остальные сессии завершены.')
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : 'Ошибка')
    } finally {
      setBusy('')
    }
  }

  async function revokeAll() {
    if (!window.confirm('Выйти на всех устройствах?')) return
    setBusy('revoke')
    try {
      await revokeAllSessions()
      await logout()
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : 'Ошибка')
      setBusy('')
    }
  }

  async function removeAccount() {
    setBusy('delete')
    setError('')
    try {
      await deleteAccount(confirm, password)
      await logout()
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : 'Ошибка')
      setBusy('')
    }
  }

  return (
    <div className="grid gap-4">
      {message ? (
        <p className="m-0 rounded-xl bg-[#D5EEE3] px-3 py-2 text-sm text-[#1B7F61]">
          {message}
        </p>
      ) : null}
      {error ? <p className="m-0 text-sm text-danger">{error}</p> : null}

      {user.has_password ? (
        <section className="grid gap-3 rounded-2xl bg-[#F3F0EA] p-4">
          <h3 className="m-0 text-sm font-bold text-ink">Смена пароля</h3>
          <input
            type="password"
            placeholder="Текущий пароль"
            value={current}
            onChange={(event) => setCurrent(event.target.value)}
            className="rounded-full border border-[#EBE7DF] bg-white px-4 py-2.5 text-sm outline-none focus:border-[#1B7F61]"
          />
          <input
            type="password"
            placeholder="Новый пароль"
            value={next}
            onChange={(event) => setNext(event.target.value)}
            className="rounded-full border border-[#EBE7DF] bg-white px-4 py-2.5 text-sm outline-none focus:border-[#1B7F61]"
          />
          <input
            type="password"
            placeholder="Повторите новый пароль"
            value={repeat}
            onChange={(event) => setRepeat(event.target.value)}
            className="rounded-full border border-[#EBE7DF] bg-white px-4 py-2.5 text-sm outline-none focus:border-[#1B7F61]"
          />
          <button
            type="button"
            onClick={() => void submitPassword()}
            disabled={busy === 'password'}
            className="w-full rounded-full bg-[#1B7F61] py-3 text-sm font-bold text-white disabled:opacity-50">
            Изменить пароль
          </button>
        </section>
      ) : null}

      <section className="grid gap-2 rounded-2xl bg-[#F3F0EA] p-4">
        <h3 className="m-0 text-sm font-bold text-ink">Сессии</h3>
        <p className="m-0 text-xs text-muted">
          Завершить все сессии на всех устройствах.
        </p>
        <button
          type="button"
          onClick={() => void revokeAll()}
          disabled={busy === 'revoke'}
          className="w-full rounded-full border border-[#1A1A1A] bg-white py-3 text-sm font-semibold text-ink disabled:opacity-50">
          Выйти со всех устройств
        </button>
      </section>

      <section className="grid gap-2 rounded-2xl bg-[#FDECEA] p-4">
        <h3 className="m-0 text-sm font-bold text-[#D92D20]">Удаление аккаунта</h3>
        <p className="m-0 text-xs text-muted">
          Удалятся профиль, история интервью, резюме и тестов. Отменить нельзя.
        </p>
        {!deleteOpen ? (
          <button
            type="button"
            onClick={() => setDeleteOpen(true)}
            className="w-full rounded-full border border-[#D92D20] bg-white py-3 text-sm font-semibold text-[#D92D20]">
            Удалить аккаунт
          </button>
        ) : (
          <div className="grid gap-2">
            <input
              value={confirm}
              onChange={(event) => setConfirm(event.target.value)}
              placeholder="Введите УДАЛИТЬ"
              className="rounded-full border border-[#D92D20] bg-white px-4 py-2.5 text-sm outline-none"
            />
            {user.has_password ? (
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Пароль"
                className="rounded-full border border-[#D92D20] bg-white px-4 py-2.5 text-sm outline-none"
              />
            ) : null}
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setDeleteOpen(false)}
                className="flex-1 rounded-full border border-[#EBE7DF] bg-white py-2.5 text-sm">
                Отмена
              </button>
              <button
                type="button"
                onClick={() => void removeAccount()}
                disabled={confirm !== 'УДАЛИТЬ' || busy === 'delete'}
                className="flex-1 rounded-full bg-[#D92D20] py-2.5 text-sm font-semibold text-white disabled:opacity-50">
                Удалить
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  )
}
