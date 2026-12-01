import { getProfile, listSquads, getSquad } from '../api.js'
import { button, element } from '../components/dom.js'
import { icon } from '../components/icons.js'
import { iniciales } from '../components/avatar.js'
import { hueco } from '../components/panel/panelCargando.js'
import { loadProfileInto, profileAvatar, profileCard, profileCardLoading, profileLink, profileShell, PROFILE_SOFT_BUTTON } from '../components/perfil.js'
import { habitText } from './habitoDiario.js'

function account(profile, onLogout) {
  const row = (label, value, href) => profileLink(href, element('span', 'flex w-full items-center justify-between gap-3',
    element('span', 'font-extrabold', label),
    element('span', 'flex shrink-0 items-center gap-2 text-sm text-ink-muted', value, icon('forward', 'h-4 w-4 shrink-0 transition-transform motion-safe:group-hover:translate-x-1'))),
  'group flex min-h-12 items-center rounded-xl px-2 hover:bg-accent-soft focus-visible:outline-2 focus-visible:outline-accent')
  return profileCard('Cuenta', null,
    element('div', 'mt-3 flex flex-col gap-1',
      row('Correo', profile.email_pendiente ? 'Cambio pendiente' : 'Gestionar', '/perfil/editar#correo'),
      row('Cambiar contraseña', '', '/perfil/editar#contrasena'),
      row('Recordatorio', profile.hora_aviso, '/perfil/editar#recordatorio'),
      button('mt-3 flex min-h-11 items-center gap-3 border-t border-hairline pt-3 font-extrabold text-[#c93400]', async (event) => {
        const control = event.currentTarget
        control.disabled = true
        try { await onLogout?.() } finally { control.disabled = false }
      }, icon('logout'), 'Cerrar sesión'),
    ),
  )
}

function habitRowLoading() {
  const row = element('div', 'flex min-h-20 items-center gap-3 rounded-2xl bg-[#f3f1f8] p-3',
    hueco('h-11 w-11 shrink-0', 'rounded-xl'),
    element('div', 'flex-1', hueco('h-3.5 w-36 max-w-full'), hueco('mt-2 h-3 w-24')),
    hueco('h-7 w-24 shrink-0'))
  row.setAttribute('aria-hidden', 'true')
  return row
}

function habits(loadSquads, loadSquad) {
  const body = element('div', 'mt-4 flex flex-col gap-3')
  const status = element('p', 'mt-3 text-sm font-semibold text-ink-muted', 'Cargando tus hábitos…')
  status.setAttribute('role', 'status')
  const count = element('p', 'shrink-0 text-sm font-semibold text-ink-muted')
  const today = element('div', 'mt-4 empty:hidden')
  const retry = button(`${PROFILE_SOFT_BUTTON} mt-3`, load, 'Reintentar')
  retry.hidden = true
  const card = profileCard('Mis hábitos', null, status, body, retry)
  const heading = card.querySelector('h2')
  const header = element('div', 'flex items-center justify-between gap-3')
  heading.before(header)
  header.append(heading, count)
  header.after(today)
  let pending = false
  async function load() {
    if (pending) return
    pending = true
    retry.hidden = true
    status.textContent = 'Cargando tus hábitos…'
    status.classList.add('sr-only')
    count.textContent = ''
    today.replaceChildren()
    body.replaceChildren(habitRowLoading(), habitRowLoading(), habitRowLoading())
    try {
      const squads = await loadSquads()
      if (!squads.length) {
        status.textContent = 'Todavía no tienes escuadrones. Tu primer hábito empieza aquí.'
        body.replaceChildren(profileLink('/escuadrones', 'Ver mis escuadrones'))
        return
      }
      const details = await Promise.allSettled(squads.map(({ id }) => loadSquad(id)))
      let failed = false
      let withHabit = 0
      let done = 0
      body.replaceChildren(...details.map((result, index) => {
        const squad = result.status === 'fulfilled' ? result.value : squads[index]
        const own = squad.miembros?.find((member) => member.es_usuario)
        const fulfilled = own?.prueba_hoy?.estado === 'cumplido'
        const state = result.status === 'rejected' ? 'No disponible' : !own?.habito ? 'Sin hábito' : fulfilled ? 'Cumplido hoy' : own.prueba_hoy?.estado === 'no_cumplido' ? 'No cumplido' : own.prueba_hoy ? 'Pendiente' : 'Sin prueba'
        const stateColor = fulfilled ? 'bg-[#e8f5ec] text-[#248a3d]' : own?.prueba_hoy ? 'bg-[#fff1e6] text-[#c93400]' : 'bg-white text-ink-muted'
        const letters = squad.nombre.trim().includes(' ') ? iniciales(squad.nombre) : squad.nombre.slice(0, 2).toUpperCase()
        const avatar = element('span', `grid h-11 w-11 shrink-0 place-items-center rounded-xl font-black text-white transition-transform motion-safe:group-hover:scale-110 motion-safe:group-hover:-rotate-6 ${index % 2 ? 'bg-streak' : 'bg-accent'}`, letters)
        avatar.setAttribute('aria-hidden', 'true')
        if (result.status === 'rejected') failed = true
        else if (own?.habito) {
          withHabit += 1
          if (fulfilled) done += 1
        }
        const title = own?.habito ? habitText(own.habito) : squad.nombre
        const text = element('div', 'min-w-0 flex-1',
          element('p', 'break-words font-extrabold', title),
          own?.habito && element('p', 'break-words text-sm font-semibold text-ink-muted', squad.nombre),
        )
        text.title = `${title} · ${squad.nombre}`
        // La entrada ya anima `translate`: al pasar el ratón la fila sube con `transform` para no pisarla.
        const row = profileLink(`/escuadrones/panel?id=${squad.id}`, [avatar, text,
          element('span', `shrink-0 rounded-full px-2.5 py-1 text-[0.8125rem] font-extrabold ${stateColor}`, state),
        ], 'entrada group flex min-h-20 items-center gap-3 rounded-2xl bg-[#f3f1f8] p-3 transition-[transform,background-color,box-shadow] hover:bg-accent-soft hover:shadow-[0_10px_18px_-12px_rgb(60_30_140/0.45)] motion-safe:hover:[transform:translateY(-2px)] focus-visible:outline-2 focus-visible:outline-accent')
        row.style.setProperty('--orden', String(index))
        return row
      }))
      if (withHabit) {
        const fill = element('span', 'block h-full rounded-full bg-positive')
        fill.style.width = `${(done / withHabit) * 100}%`
        const bar = element('div', 'mt-2 h-2.5 overflow-hidden rounded-full bg-[#f3f1f8]', fill)
        bar.dataset.barras = ''
        bar.setAttribute('aria-hidden', 'true')
        today.replaceChildren(element('p', 'text-sm font-extrabold', `Hoy: ${done} de ${withHabit} ${withHabit === 1 ? 'cumplido' : 'cumplidos'}`), bar)
      }
      count.textContent = `${squads.length} ${squads.length === 1 ? 'escuadrón' : 'escuadrones'}`
      status.textContent = ''
      retry.hidden = !failed
    } catch {
      body.replaceChildren()
      status.textContent = 'No se han podido cargar tus hábitos.'
      retry.hidden = false
    } finally {
      status.classList.remove('sr-only')
      pending = false
    }
  }
  void load()
  return card
}

function perfilCargando() {
  return element('div', 'profile-grid',
    element('div', 'profile-identity', profileCardLoading(
      element('div', 'mt-4 flex flex-col items-center gap-2', hueco('h-24 w-24'), hueco('mt-4 h-7 w-32'), hueco('h-4 w-44 max-w-full'), hueco('mt-5 h-11 w-36')))),
    element('div', 'profile-summary min-w-0', profileCardLoading(
      element('div', 'mt-4 flex flex-col gap-3', habitRowLoading(), habitRowLoading(), habitRowLoading()))),
    element('div', 'profile-account', profileCardLoading(
      element('div', 'mt-8 flex flex-col gap-10 px-2', hueco('h-4 w-full'), hueco('h-4 w-full'), hueco('h-4 w-full'), hueco('h-4 w-32')))),
  )
}

export function perfilScreen({ onLogout, racha = null, api = { getProfile, listSquads, getSquad } } = {}) {
  const hasStreak = Number.isInteger(racha) && racha >= 0
  const shell = profileShell('Mi perfil', onLogout)
  loadProfileInto(shell, api.getProfile, (profile) => {
    const avatar = element('div', 'relative mx-auto w-fit', profileAvatar(profile))
    const camera = profileLink('/perfil/editar#foto', icon('camera'), 'absolute -right-1 bottom-0 grid h-11 w-11 place-items-center rounded-full bg-accent text-white ring-4 ring-white transition-transform motion-safe:hover:scale-110 focus-visible:outline-2 focus-visible:outline-accent')
    camera.setAttribute('aria-label', 'Cambiar foto de perfil')
    avatar.append(camera)
    const band = element('div', 'absolute inset-x-0 top-0 -z-10 h-29 rounded-t-[inherit] bg-linear-to-br from-accent/25 via-accent/10 to-streak/25')
    band.setAttribute('aria-hidden', 'true')
    const identity = profileCard('Tu perfil', null,
      element('div', 'mt-4 flex flex-col items-center gap-2 text-center', avatar,
        element('p', 'mt-2 max-w-full break-words text-2xl font-black', profile.nickname),
        element('p', 'max-w-full break-all font-semibold text-ink-muted', profile.email),
        hasStreak && element('p', 'mt-1 inline-flex items-center gap-2 rounded-full bg-[#fff1e6] px-4 py-1.5 text-sm font-black text-[#c93400]',
          icon('flame', 'h-4 w-4'), `${racha} ${racha === 1 ? 'día' : 'días'} de racha`),
        profile.email_pendiente && element('p', 'rounded-2xl bg-accent-soft p-3 text-sm font-bold text-accent', `Pendiente de confirmar: ${profile.email_pendiente}`),
        profileLink('/perfil/editar', 'Editar perfil', `${PROFILE_SOFT_BUTTON} mt-3`),
      ),
    )
    identity.classList.add('relative', 'isolate')
    identity.prepend(band)
    return element('div', 'profile-grid',
      element('div', 'profile-identity', identity),
      element('div', 'profile-summary min-w-0', habits(api.listSquads, api.getSquad)),
      element('div', 'profile-account', account(profile, onLogout)),
    )
  }, perfilCargando())
  return shell.root
}
