# B_GameManager

**Родитель / тип:** GameModeBase

Единственный координатор партии. Проверяет допустимость действия, запускает его, списывает ходы, завершает раунд и проверяет победу/поражение.

## Поля
- `RoundIndex: int`
- `MaxRounds: int`
- `CurrentRound: B_Round`
- `Bunker: B_Bunker`
- `Phase: enum`

## Методы / события
- `StartGame()`
- `StartRound()`
- `TryAction(Action)`
- `ResolveRound()`
- `EndGame()`
- `OnGameStateChanged [dispatcher]`
