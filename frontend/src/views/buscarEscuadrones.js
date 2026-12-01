import { accountMenu } from '../components/accountMenu.js'
import { pillLink } from '../components/buttons.js'
import { button, element } from '../components/dom.js'
import { icon } from '../components/icons.js'
import { landingNav } from '../components/landing/landingNav.js'
import { escuadronCargando, escuadronResultado, normalizeSearch } from '../components/buscador/escuadronResultado.js'
import { unirseDialog } from '../components/buscador/unirseDialog.js'
import { squadSearchApi, squadSearchError } from '../buscador-api.js'
import { rememberSquad } from '../session.js'

const libres = (squad) => squad.capacidad - squad.miembrosActuales
const ORDENES = [
  ['Racha', (a, b) => b.racha - a.racha],
  ['Plazas', (a, b) => libres(b) - libres(a)],
  // El id crece con cada escuadrón creado, así que el mayor es el más nuevo.
  ['Nuevos', (a, b) => b.id - a.id],
]
const FILTROS = [
  ['Con plazas', 'userPlus', (squad) => libres(squad) > 0],
  ['Racha activa', 'flame', (squad) => squad.racha > 0],
]
const animar = () => window.matchMedia?.('(prefers-reduced-motion: no-preference)').matches

export function buscarEscuadronesScreen({ onLogout, loadProfile, api = squadSearchApi } = {}) {
  let squads = []
  let loading = false
  let requestVersion = 0
  let searchTimer
  let orden = 0
  const activos = new Set()
  const title = element('h1', 'text-[2rem] leading-tight font-black tracking-tight lg:text-[2.5rem]', 'Buscar escuadrones')
  const search = element('input', 'min-w-0 flex-1 bg-transparent py-3 font-semibold outline-none')
  search.type = 'search'
  search.id = 'buscar-escuadrones'
  search.placeholder = 'Busca por nombre…'
  search.autocomplete = 'off'
  const label = element('label', 'sr-only', 'Buscar escuadrones por nombre')
  label.htmlFor = search.id
  const count = element('span', 'squad-search-count')
  const borrar = button('squad-search-clear', () => { search.value = ''; void load(); search.focus() }, icon('close', 'h-4 w-4'))
  borrar.setAttribute('aria-label', 'Borrar búsqueda')
  borrar.hidden = true
  const searchBox = element('div', 'squad-search glass', icon('search'), label, search, borrar, count)
  const pastilla = element('span', 'cambio-pastilla absolute inset-y-1 left-1 w-[calc((100%-0.5rem)/3)] rounded-full bg-accent shadow-[0_6px_16px_-8px_rgb(91_44_240/0.8)]')
  pastilla.setAttribute('aria-hidden', 'true')
  const sortButtons = ORDENES.map(([text], index) => button(
    'relative min-h-10 rounded-full px-4 text-[0.875rem] font-extrabold text-[#3a3a3c] aria-pressed:text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent motion-safe:transition-colors motion-safe:duration-300',
    () => { orden = index; render() }, text))
  const sort = element('div', 'glass relative grid w-full grid-cols-3 rounded-full p-1 sm:w-auto', pastilla, ...sortButtons)
  sort.setAttribute('role', 'group')
  sort.setAttribute('aria-label', 'Ordenar escuadrones')
  const filterButtons = FILTROS.map(([text, nombreIcono], index) => button('squad-filter', () => {
    if (!activos.delete(index)) activos.add(index)
    render()
  }, icon(nombreIcono, 'h-4 w-4 shrink-0'), text))
  const filtros = element('div', 'flex flex-wrap gap-2', ...filterButtons)
  filtros.setAttribute('role', 'group')
  filtros.setAttribute('aria-label', 'Filtrar escuadrones')
  const list = element('ul', 'grid gap-3 md:grid-cols-2 lg:grid-cols-3')
  list.setAttribute('aria-label', 'Escuadrones públicos')
  const status = element('p', 'sr-only')
  status.setAttribute('role', 'status')
  const error = element('p', 'squad-error')
  error.setAttribute('role', 'alert')
  const retry = button('squad-cancel', load, 'Reintentar')
  retry.hidden = true
  const emptyTitle = element('h3', 'mt-3 text-xl font-black')
  const emptyText = element('p', 'mt-2 font-semibold text-ink-muted')
  const clear = button('squad-cancel', () => {
    activos.clear()
    if (search.value) { search.value = ''; void load() } else render()
    search.focus()
  })
  const empty = element('div', 'squad-empty', icon('search', 'mx-auto h-9 w-9 text-accent'), emptyTitle, emptyText,
    pillLink({ href: '/escuadrones/nuevo', className: 'mt-4 w-full sm:w-auto' }, icon('plus'), 'Crear un escuadrón'), clear)
  empty.hidden = true
  const createCard = element('section', 'squad-create-card mt-3 md:flex md:items-center md:justify-between md:gap-6',
    element('div', '', element('h2', 'text-lg font-black', '¿No encuentras el tuyo?'),
      element('p', 'mt-1 font-semibold text-ink-muted', 'Crea un escuadrón o entra con el código que te han pasado.')),
    element('div', 'mt-4 flex shrink-0 flex-wrap gap-3 md:mt-0',
      pillLink({ href: '/escuadrones/nuevo', variant: 'secondary' }, icon('plus'), 'Crear un escuadrón'),
      pillLink({ href: '/escuadrones/unirse', variant: 'secondary' }, icon('join'), 'Tengo un código')))
  const results = element('section', 'mt-6 min-w-0',
    element('div', 'mb-3 flex flex-wrap items-center justify-between gap-3', filtros, sort),
    error, retry, list, empty, createCard, status)
  results.setAttribute('aria-label', 'Resultados de búsqueda')

  const modal = unirseDialog({ api, onUpdate(updated) {
    // El listado del backend excluye los escuadrones a los que ya perteneces.
    squads = squads.filter((squad) => squad.id !== updated.id)
    rememberSquad(updated.id)
    render()
  }, onClose(id) {
    const action = [...list.querySelectorAll('[data-squad-action]')].find((node) => node.dataset.squadAction === String(id) && !node.disabled)
    const target = action ?? search
    target.focus()
  }, onUnavailable: () => { void load() } })

  // Las tarjetas solo entran animadas tras cargar; al ordenar o al unirse no deben parpadear.
  function render(entrar = false) {
    const query = normalizeSearch(search.value.trim())
    const filtered = loading ? [] : squads.filter((squad) => squad.publico && normalizeSearch(squad.nombre).includes(query)
      && [...activos].every((index) => FILTROS[index][2](squad)))
    // Los completos van siempre al final, sea cual sea el orden.
    filtered.sort((a, b) => (libres(a) <= 0) - (libres(b) <= 0) || ORDENES[orden][1](a, b))
    sort.style.setProperty('--opcion', String(orden))
    sortButtons.forEach((node, index) => node.setAttribute('aria-pressed', String(index === orden)))
    filterButtons.forEach((node, index) => node.setAttribute('aria-pressed', String(activos.has(index))))
    borrar.hidden = !search.value
    const contadorAntes = count.textContent
    count.textContent = loading ? 'Buscando…' : `${filtered.length} ${filtered.length === 1 ? 'resultado' : 'resultados'}`
    if (!loading && count.textContent !== contadorAntes && animar()) {
      count.animate([{ transform: 'scale(1)' }, { transform: 'scale(1.2)' }, { transform: 'scale(1)' }], { duration: 300, easing: 'ease-out' })
    }
    status.textContent = loading ? 'Cargando escuadrones…' : count.textContent
    const antes = new Map([...list.children].map((node) => [node.dataset.squadId, node.getBoundingClientRect()]))
    list.replaceChildren(...(loading ? Array.from({ length: 3 }, escuadronCargando) : filtered.map((squad, index) => {
      const row = escuadronResultado(squad, search.value, (value) => modal.open(value, document.activeElement))
      row.dataset.squadId = squad.id
      if (entrar) {
        row.classList.add('entrada')
        row.style.setProperty('--orden', String(Math.min(index, 6)))
      }
      return row
    })))
    // Al ordenar o filtrar, cada tarjeta se desliza desde su sitio anterior y las nuevas aparecen.
    if (!loading && !entrar && animar()) {
      for (const row of list.children) {
        const previa = antes.get(row.dataset.squadId)
        const actual = row.getBoundingClientRect()
        row.animate(previa
          ? [{ transform: `translate(${previa.left - actual.left}px, ${previa.top - actual.top}px)` }, { transform: 'none' }]
          : [{ opacity: 0, transform: 'scale(0.95)' }, { opacity: 1, transform: 'none' }],
        { duration: 400, easing: 'cubic-bezier(0.3, 1.2, 0.5, 1)' })
      }
    }
    empty.hidden = loading || filtered.length > 0 || Boolean(error.textContent)
    clear.hidden = !query && !activos.size
    clear.textContent = query || !activos.size ? 'Limpiar búsqueda' : 'Quitar filtros'
    // Sin resultados no hay nada que ordenar, y el estado vacío ya ofrece crear un escuadrón.
    // Mientras carga se mantienen como estaban para que no parpadeen al escribir.
    if (!loading) {
      sort.hidden = !empty.hidden
      createCard.hidden = !empty.hidden
      filtros.hidden = !squads.length
    }
    emptyTitle.textContent = query ? 'No encontramos tu escuadrón'
      : activos.size ? 'Ningún escuadrón cumple los filtros' : 'No hay escuadrones públicos a los que unirte'
    emptyText.textContent = query ? 'Prueba otro nombre o crea el tuyo.'
      : activos.size ? 'Quita algún filtro o crea el tuyo.' : 'Crea uno y comparte el código con tu gente.'
  }
  async function load() {
    clearTimeout(searchTimer)
    const version = ++requestVersion
    loading = true
    error.textContent = ''
    retry.hidden = true
    results.setAttribute('aria-busy', 'true')
    render()
    try {
      const updated = await api.list(search.value.trim())
      if (version === requestVersion) squads = updated
    } catch (cause) {
      if (version === requestVersion) {
        squads = []
        error.textContent = squadSearchError(cause, 'No se han podido cargar los escuadrones. Comprueba la conexión y vuelve a intentarlo.')
        retry.hidden = false
      }
    } finally {
      if (version === requestVersion) { loading = false; results.setAttribute('aria-busy', 'false'); render(true) }
    }
  }
  search.addEventListener('input', () => {
    clearTimeout(searchTimer)
    // Invalida ya la respuesta anterior, incluso durante la espera entre teclas.
    requestVersion++
    loading = true
    error.textContent = ''
    retry.hidden = true
    results.setAttribute('aria-busy', 'true')
    render()
    searchTimer = setTimeout(() => { if (search.isConnected) void load() }, 250)
  })
  const backdrop = element('div', 'access-backdrop pointer-events-none fixed inset-0 -z-10')
  backdrop.setAttribute('aria-hidden', 'true')
  const page = element('div', 'relative isolate min-h-dvh overflow-x-clip font-rounded text-ink antialiased', backdrop,
    landingNav({ cuenta: accountMenu({ onLogout, loadProfile }), zona: 'escuadrones' }),
    element('main', 'mx-auto w-full max-w-6xl px-4 pt-6 pb-12 sm:px-8 lg:pt-10',
      title, element('p', 'mt-2 font-semibold text-ink-muted', 'Encuentra tu escuadrón y empieza a sumar días juntos.'),
      searchBox, results), modal.node)
  void load()
  return page
}
