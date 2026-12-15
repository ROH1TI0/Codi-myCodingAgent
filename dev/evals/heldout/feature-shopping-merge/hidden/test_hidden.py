from shopping import ShoppingList


def test_merge_adds_quantities_case_insensitively():
    mine, theirs = ShoppingList(), ShoppingList()
    mine.add("Milk", 1)
    mine.add("eggs", 6)
    theirs.add("milk", 2)
    theirs.add("Bread")
    assert mine.merge(theirs) is mine
    assert mine.items == {"Milk": 3, "eggs": 6, "Bread": 1}
    assert theirs.items == {"milk": 2, "Bread": 1}


def test_merge_empty():
    mine = ShoppingList()
    mine.add("tea", 2)
    mine.merge(ShoppingList())
    assert mine.quantity("TEA") == 2
