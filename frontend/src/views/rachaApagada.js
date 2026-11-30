import { getSquad, usarSalvavidas } from '../api.js'
import { appLayout } from '../components/appLayout.js'
import { pillClass, pillLink } from '../components/buttons.js'
import { card, cardLabel, cardValue } from '../components/card.js'
import { button, element } from '../components/dom.js'
import { squadNavigation } from '../components/panel/navigation.js'

export function rachaApagadaScreen({ api = { getSquad, usarSalvavidas } } = {}) {
  const id = new URLSearchParams(window.location.search).get('id')
  const valido = /^[1-9]\d*$/.test(id ?? '')
  const volver = pillLink({ href: valido ? `/escuadrones/panel?id=${id}` : '/escuadrones', variant: 'secondary' },
    valido ? 'Volver al panel' : 'Mis escuadrones')
  const contenido = card('flex flex-col items-start gap-4')
  const aviso = element('p', 'font-bold text-ink-muted')
  aviso.setAttribute('role', 'status')
  const body = element('div', 'mx-4 mt-5 grid max-w-xl gap-4 lg:mx-0', contenido, aviso, volver)
  const root = appLayout({ active: 'escuadron', kicker: 'Escuadrón', title: 'Salvavidas de racha',
    body, navItems: squadNavigation(valido ? id : null) })

  function pintar(estado) {
    const dias = estado.racha || estado.salvavidas_racha_recuperable
    const unidad = dias === 1 ? 'día' : 'días'
    const disponible = estado.salvavidas_disponible === true
    const titulo = estado.racha > 0 ? 'Racha activa' : 'Racha apagada'
    const cupo = estado.salvavidas_usado_este_mes ? '0 de 1 usos disponibles este mes' : '1 de 1 usos disponibles este mes'
    const detalle = estado.racha > 0 ? `Tu escuadrón lleva ${dias} ${unidad} de racha.`
      : disponible ? `Recupera la racha de ${dias} ${unidad} hoy antes de las 23:59 (hora peninsular).`
        : 'Ahora mismo el escuadrón no puede recuperar la racha.'
    const usar = button(`${pillClass()} disabled:cursor-default disabled:opacity-50`, async () => {
      usar.disabled = true
      aviso.textContent = 'Recuperando la racha…'
      try {
        pintar(await api.usarSalvavidas(id))
        aviso.textContent = '¡Racha recuperada!'
      } catch (error) {
        await cargar(error.data?.detail || 'No se ha podido confirmar la recuperación. Revisa el estado de la racha.')
      }
    }, 'Usar salvavidas')
    usar.disabled = !disponible
    contenido.replaceChildren(cardLabel(titulo, { icon: 'flame' }), cardValue(detalle), element('p', 'font-semibold', cupo), usar)
  }

  async function cargar(mensaje = '') {
    contenido.replaceChildren()
    aviso.textContent = 'Consultando la racha…'
    try {
      const estado = await api.getSquad(id)
      if (typeof estado.salvavidas_disponible !== 'boolean') {
        aviso.textContent = 'El salvavidas todavía no está disponible para este escuadrón.'
        return
      }
      pintar(estado)
      aviso.textContent = mensaje
    } catch (error) {
      aviso.textContent = error.data?.detail || 'No se ha podido consultar la racha.'
      contenido.append(button(pillClass('secondary'), () => cargar(), 'Reintentar'))
    }
  }

  if (valido) void cargar()
  else aviso.textContent = 'Selecciona un escuadrón para consultar su racha.'
  return root
}
