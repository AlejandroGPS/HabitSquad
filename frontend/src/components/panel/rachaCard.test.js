import { describe, expect, it } from 'vitest'
import { rachaCard } from './rachaCard.js'

describe('rachaCard', () => {
  it('muestra los días seguidos y la mascota decorativa', () => {
    const card = rachaCard({ racha: 12 })

    expect(card.textContent).toBe('Racha12días seguidosCinta azul')
    expect(card.querySelector('img').alt).toBe('')
    expect(card.classList.contains('row-span-2')).toBe(true)
  })

  it('usa el singular con un día', () => {
    expect(rachaCard({ racha: 1 }).textContent).toContain('1día seguido')
  })

  it('empieza en 0 sin datos y acepta otra colocación', () => {
    const card = rachaCard({ className: 'col-span-2' })

    expect(rachaCard().textContent).toContain('0días seguidos')
    expect(card.classList.contains('col-span-2')).toBe(true)
  })

  it.each([
    [1, 'blanca', 'Cinta blanca'],
    [6, 'blanca', 'Cinta blanca'],
    [7, 'azul', 'Cinta azul'],
    [29, 'azul', 'Cinta azul'],
    [30, 'morada', 'Cinta morada'],
    [99, 'morada', 'Cinta morada'],
    [100, 'negra', 'Cinta negra'],
    [1000, 'negra', 'Cinta negra'],
  ])('con una racha de %i la llama tiene la cinta %s', (racha, nivel, nombre) => {
    const card = rachaCard({ racha })

    expect(card.querySelector('.racha-llama').dataset.nivel).toBe(nivel)
    expect(card.textContent).toContain(nombre)
    expect(card.querySelector('img').getAttribute('src')).toMatch(new RegExp(`/mascota-cinta-${nivel}\\.webp$`))
  })

  it('con la racha a 0 la llama está apagada y no muestra ningún nivel', () => {
    const card = rachaCard({ racha: 0 })

    expect(card.querySelector('.racha-llama').dataset.nivel).toBe('apagada')
    expect(card.textContent).toBe('Racha0días seguidos')
    expect(card.querySelector('img').getAttribute('src')).toMatch(/\/mascota\.webp$/)
  })
})
