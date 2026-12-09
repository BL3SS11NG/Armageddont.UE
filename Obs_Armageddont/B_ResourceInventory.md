# B_ResourceInventory

**Родитель / тип:** Object

Единственное место хранения количества ресурсов. Без лимита склада.

## Поля
- `Amounts: map<E_ResourceType,int>`

## Методы / события
- `AddResource(Type,n)`
- `CanAfford(Cost)`
- `Spend(Cost)`
- `GetAmount(Type)`
