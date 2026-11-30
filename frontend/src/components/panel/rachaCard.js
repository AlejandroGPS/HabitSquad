import mascotUrl from '../../assets/mascota.webp'
import cintaAzul from '../../assets/mascota-cinta-azul.webp'
import cintaBlanca from '../../assets/mascota-cinta-blanca.webp'
import cintaMorada from '../../assets/mascota-cinta-morada.webp'
import cintaNegra from '../../assets/mascota-cinta-negra.webp'
import { card, cardLabel } from '../card.js'
import { element } from '../dom.js'

// De mayor a menor: gana el primer nivel que la racha alcanza.
const NIVELES = [
  { desde: 100, id: 'negra', nombre: 'Cinta negra', imagen: cintaNegra },
  { desde: 30, id: 'morada', nombre: 'Cinta morada', imagen: cintaMorada },
  { desde: 7, id: 'azul', nombre: 'Cinta azul', imagen: cintaAzul },
  { desde: 1, id: 'blanca', nombre: 'Cinta blanca', imagen: cintaBlanca },
  { desde: 0, id: 'apagada', imagen: mascotUrl },
]

export function rachaCard({ racha = 0, className = 'row-span-2' } = {}) {
  const nivel = NIVELES.find(({ desde }) => racha >= desde)
  const mascot = element('img', 'block h-24 w-auto select-none lg:h-36')
  mascot.src = nivel.imagen
  mascot.alt = ''
  mascot.draggable = false
  const llama = element('span', 'racha-llama -mb-1 mt-auto self-end motion-safe:animate-bob', mascot)
  llama.dataset.nivel = nivel.id

  return card(
    `${className} flex flex-col overflow-hidden bg-gradient-to-br from-[#d4460c] to-[#a83400] text-white`,
    cardLabel('Racha', { icon: 'flame', className: 'text-white' }),
    element('p', 'mt-1 text-[3.75rem] leading-none font-black lg:text-[5rem]', String(racha)),
    element('p', 'font-extrabold', racha === 1 ? 'día seguido' : 'días seguidos'),
    nivel.nombre &&
      element(
        'p',
        'mt-2 w-fit rounded-full bg-black/15 px-2.5 py-0.5 text-[0.8125rem] font-extrabold',
        nivel.nombre,
      ),
    llama,
  )
}
