# B_Bunker

**Родитель / тип:** Object

Владеет ресурсами и блоками. При ударе расходует до двух подходящих блоков; вычисляет урон, а лишние блоки сохраняет.

## Поля
- `Health: int`
- `MaxHealth: int`
- `Inventory: B_ResourceInventory`
- `Blocks: B_DefenseBlock[]`
- `RepairUsed: bool`

## Методы / события
- `ApplyDamage(n)`
- `AddBlock(Type)`
- `ResolveDefense(Type)`
- `Repair()`
- `GetHealth()`
