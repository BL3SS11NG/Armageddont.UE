# B_Round

**Родитель / тип:** Object

Хранит состояние одного раунда, скрытую угрозу, оставшиеся действия и результаты проверок.

## Поля
- `Catastrophe: B_Catastrophe`
- `RemainingTurns: int`
- `RevealedClues: map`

## Методы / события
- `Init()`
- `ConsumeTurns(n)`
- `CheckClue(Type)`
- `HasChecked(Type)`
