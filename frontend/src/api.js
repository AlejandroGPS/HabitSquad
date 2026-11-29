import { clearSession, getSession, saveSession } from './session.js'

export const SESSION_EXPIRED_EVENT = 'habitsquad:session-expired'

export class ApiError extends Error {
  constructor(status, data = null) {
    super(`La API respondió con el estado ${status}.`)
    this.name = 'ApiError'
    this.status = status
    this.data = data
  }
}

async function readJson(response) {
  try {
    return await response.json()
  } catch {
    return null
  }
}

async function postJson(path, body) {
  const response = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return response.status === 204 ? null : readJson(response)
}

function expireSession() {
  clearSession()
  window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT))
}

export async function register({ email, nickname, password, password_confirm }) {
  return await postJson('/api/auth/register/', { email, nickname, password, password_confirm })
}

export async function login({ email, password }) {
  saveSession(await postJson('/api/auth/token/', { email, password }))
}

export async function requestPasswordReset(email) {
  await postJson('/api/auth/password-reset/', { email })
}

export async function confirmPasswordReset({ uid, token, newPassword, confirmation }) {
  await postJson('/api/auth/password-reset/confirm/', {
    uid,
    token,
    new_password: newPassword,
    new_password_confirm: confirmation,
  })
}

export async function confirmEmailVerification({ uid, token }) {
  await postJson('/api/auth/email-verification/confirm/', { uid, token })
}

export async function requestEmailVerification(email) {
  await postJson('/api/auth/email-verification/', { email })
}

export async function joinSquad(codigoInvitacion) {
  const response = await authFetch('/api/escuadrones/unirse/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ codigo_invitacion: codigoInvitacion }),
  })
  const data = await readJson(response)
  if (!response.ok) throw new ApiError(response.status, data)
  return data
}

let pendingRefresh = null

// El backend revoca cada refresh al usarlo: dos renovaciones simultáneas con
// el mismo token harían fallar la segunda y cerrarían la sesión.
export function refreshSession() {
  pendingRefresh ??= (async () => {
    const session = getSession()
    if (!session) {
      expireSession()
      throw new ApiError(401)
    }
    try {
      saveSession(
        await postJson('/api/auth/token/refresh/', { refresh: session.refresh }),
      )
    } catch (error) {
      if (error instanceof ApiError) expireSession()
      throw error
    }
  })().finally(() => {
    pendingRefresh = null
  })
  return pendingRefresh
}

function withAccess(options, access) {
  const headers = new Headers(options.headers)
  headers.set('Authorization', `Bearer ${access}`)
  return { ...options, headers }
}

export async function authFetch(path, options = {}) {
  const session = getSession()
  if (!session) {
    expireSession()
    throw new ApiError(401)
  }

  const response = await fetch(path, withAccess(options, session.access))
  if (response.status !== 401) return response

  if (getSession()?.access === session.access) await refreshSession()
  const renewed = getSession()
  if (!renewed) throw new ApiError(401)
  return fetch(path, withAccess(options, renewed.access))
}

export async function createSquad(nombre) {
  const response = await authFetch('/api/escuadrones/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ nombre }),
  })
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function listSquads() {
  const response = await authFetch('/api/escuadrones/')
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function listPublicSquads(query = '') {
  const params = new URLSearchParams()
  if (query.trim()) params.set('q', query.trim())
  const path = `/api/escuadrones/publicos/${params.size ? `?${params}` : ''}`
  const response = await authFetch(path)
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function joinPublicSquad(squadId) {
  const response = await authFetch(`/api/escuadrones/${squadId}/unirse/`, { method: 'POST' })
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function getSquad(squadId) {
  const response = await authFetch(`/api/escuadrones/${squadId}/`)
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function usarSalvavidas(squadId) {
  const response = await authFetch(`/api/escuadrones/${squadId}/salvavidas/`, { method: 'POST' })
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function getSquadConfiguration(squadId) {
  const response = await authFetch(`/api/escuadrones/${squadId}/configuracion/`)
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function updateSquadConfiguration(squadId, changes) {
  const response = await authFetch(`/api/escuadrones/${squadId}/configuracion/`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(changes),
  })
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function expelMember(squadId, userId) {
  const response = await authFetch(`/api/escuadrones/${squadId}/miembros/${userId}/`, { method: 'DELETE' })
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
}

function proofPath(squadId, proofId) {
  return `/api/escuadrones/${squadId}/pruebas/${proofId}/`
}

export async function uploadProof(squadId, photo) {
  const body = new FormData()
  body.append('foto', photo)
  const response = await authFetch(`/api/escuadrones/${squadId}/prueba/`, {
    method: 'POST',
    body,
  })
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function getProof(squadId, proofId) {
  const response = await authFetch(proofPath(squadId, proofId))
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function getProofVotes(squadId, proofId) {
  const response = await authFetch(`${proofPath(squadId, proofId)}votos/`)
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function castProofVote(squadId, proofId, voto) {
  const response = await authFetch(`${proofPath(squadId, proofId)}votos/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ voto }),
  })
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function getDailyHabit(squadId) {
  const response = await authFetch(`/api/escuadrones/${squadId}/habito/`)
  // El selector ya ha comprobado que el escuadrón existe y pertenece al usuario.
  if (response.status === 404) {
    const data = await readJson(response)
    if (data == null) return null
    throw new ApiError(404, data)
  }
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function saveDailyHabit(squadId, habit) {
  const response = await authFetch(`/api/escuadrones/${squadId}/habito/`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(habit),
  })
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
  return readJson(response)
}

export async function getVapidPublicKey() {
  const response = await fetch('/api/alertas/vapid-public-key/')
  const data = await readJson(response)
  if (!response.ok) throw new ApiError(response.status, data)
  return data.public_key
}

export async function savePushSubscription({ endpoint, keys }) {
  const response = await authFetch('/api/alertas/suscripcion/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ endpoint, keys: { p256dh: keys.p256dh, auth: keys.auth } }),
  })
  const data = await readJson(response)
  if (!response.ok) throw new ApiError(response.status, data)
  return data
}

export async function deletePushSubscription(endpoint) {
  const response = await authFetch('/api/alertas/suscripcion/', {
    method: 'DELETE',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ endpoint }),
  })
  if (!response.ok) throw new ApiError(response.status, await readJson(response))
}

// Los avisos de este navegador son de la cuenta que los activó: al salir se dan de baja para que
// no le lleguen a quien entre después. Va con el access sin renovar para no expirar la sesión a medias.
async function darDeBajaAvisos(session) {
  try {
    const registration = await navigator.serviceWorker?.getRegistration()
    const subscription = await registration?.pushManager?.getSubscription()
    if (!subscription) return
    await fetch('/api/alertas/suscripcion/', {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${session.access}` },
      body: JSON.stringify({ endpoint: subscription.endpoint }),
    }).catch(() => {})
    await subscription.unsubscribe()
  } catch {
    // Sin service worker o sin permiso no hay nada que dar de baja.
  }
}

export async function logout() {
  const session = getSession()
  clearSession()
  if (!session) return
  await darDeBajaAvisos(session)
  try {
    await postJson('/api/auth/logout/', { refresh: session.refresh })
  } catch {
    // Si el refresh ya caducó o no hay conexión, la sesión local queda cerrada igual.
  }
}

async function profileRequest(path = '', options = {}) {
  const response = await authFetch(`/api/perfil/${path}`, options)
  const data = await readJson(response)
  if (!response.ok) throw new ApiError(response.status, data)
  return data
}

export function getProfile() {
  return profileRequest()
}

export function updateProfile(changes) {
  return profileRequest('', {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(changes),
  })
}

export function uploadProfilePhoto(photo) {
  const body = new FormData()
  body.append('foto', photo)
  return profileRequest('foto/', { method: 'POST', body })
}

export function requestProfileEmail(email) {
  return profileRequest('email/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: email.trim().toLowerCase() }),
  })
}

export function confirmProfileEmail({ uid, token }) {
  return postJson('/api/perfil/email/confirm/', { uid, token })
}

export function changeProfilePassword({ password_actual, password, password_confirm }) {
  return profileRequest('password/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ password_actual, password, password_confirm }),
  })
}
