# B_GameAction

**Родитель / тип:** Object

Общая база действий. Context — ссылка на B_GameManager; наследники задают свои проверки и эффект.

## Поля
- `TurnCost: int`
- `ResourceCost: S_ResourceCost`

## Методы / события
- `CanExecute(Context): bool`
- `Execute(Context): bool`
