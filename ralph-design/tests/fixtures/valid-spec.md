# Checkout cart

## Product outcome

A shopper can check out a cart.

## Done condition

Done when checkout records the order.

User-visible flow: yes

## Requirements

1. As a shopper, I want to check out a cart, so that I can place an order.

## Architecture

- Cart module owns checkout.

## UI decisions

- Checkout view shows the cart and a confirm action.

## Security

No security surface.

## Constraints

- Keep the public cart API.

## Out of scope

- Payment capture.

## Acceptance criteria

1. Confirming checkout stores the order.

## Test seams

- Cart.checkout

## Implementation slices

### Slice 1: Record checkout

- Observable behavior: checkout stores the order
- Seams: Cart.checkout
- Strategy: tdd
- Levels: unit
- Depends on: none
