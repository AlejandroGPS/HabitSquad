import { element } from '../components/dom.js'
import { icon } from '../components/icons.js'
import {
  empezarSection,
  escuadronSection,
  heroSection,
  landingFooter,
  landingNav,
  pasosSection,
} from '../components/landing/index.js'

// Al ir de la portada a tus escuadrones, el botón pulsado vuela hasta «Mis escuadrones» en la barra de arriba.
function irAMisEscuadrones(event, navigate) {
  const link = event.target.closest('a[href="/escuadrones"]')
  if (!link || !navigate || !document.startViewTransition) return
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
  if (window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches) return
  event.preventDefault()
  event.stopPropagation()
  link.style.setProperty('view-transition-name', 'mis-escuadrones')
  const destino = () => document.querySelector('[data-zona="escuadrones"]')
  const transicion = document.startViewTransition(() => {
    navigate('/escuadrones')
    destino()?.style.setProperty('view-transition-name', 'mis-escuadrones')
  })
  transicion.finished.finally(() => destino()?.style.removeProperty('view-transition-name'))
}

// `cuenta` solo llega con la sesión iniciada: entonces la portada lleva a la app en vez de pedir la cuenta.
export function presentacionScreen({ navigate, cuenta } = {}) {
  const pasos = pasosSection()
  const escuadron = escuadronSection()
  const empezar = empezarSection({ navigate })
  const tengoCodigo = empezar.querySelector('#tengo-codigo')

  const backdrop = element('div', 'access-backdrop pointer-events-none fixed inset-0 -z-10')
  backdrop.setAttribute('aria-hidden', 'true')

  // Al llegar desde otra pantalla con /#seccion, la portada baja sola a esa sección.
  const destino = window.location.hash.slice(1)
  if (destino && window.requestAnimationFrame) {
    requestAnimationFrame(() => document.getElementById(destino)?.scrollIntoView())
  }

  let derecha = cuenta
  if (cuenta) {
    // Al bajar por la portada el texto se recoge y queda solo el icono (ver .boton-app-texto).
    const app = element('a', [
      'group inline-flex h-11 items-center rounded-full bg-white px-3 font-extrabold whitespace-nowrap text-accent',
      'shadow-[0_1px_2px_rgb(0_0_0/0.08),0_8px_20px_-12px_rgb(60_30_140/0.35)] hover:bg-accent-soft',
      'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent',
    ].join(' '), icon('users', 'h-5 w-5 shrink-0'),
    element('span', 'boton-app-texto items-center gap-2', 'Mis escuadrones',
      icon('forward', 'h-4 w-4 shrink-0 motion-safe:transition-transform group-hover:translate-x-0.5')))
    app.href = '/escuadrones'
    app.dataset.link = ''
    derecha = element('div', 'flex items-center gap-2', app, cuenta)
  }

  const pagina = element(
    'div',
    'relative isolate flex min-h-dvh flex-col overflow-x-clip font-rounded text-ink antialiased',
    backdrop,
    landingNav({ secciones: [pasos, escuadron, tengoCodigo], cuenta: derecha }),
    element('main', 'flex flex-col', heroSection({ conSesion: Boolean(cuenta) }), pasos, escuadron, empezar),
    landingFooter(),
  )
  pagina.addEventListener('click', (event) => irAMisEscuadrones(event, navigate))
  return pagina
}
