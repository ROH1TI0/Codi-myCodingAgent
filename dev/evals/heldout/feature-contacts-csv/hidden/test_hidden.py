import csv
import io

from contacts import AddressBook, Contact


def test_csv_output():
    book = AddressBook()
    book.add(Contact("zoe", "zoe@example.com", "555-0101"))
    book.add(Contact("Lee, Ann", "ann@example.com"))
    book.add(Contact('Bo "B" Smith', "bo@example.com", "555-0102"))
    text = book.to_csv()
    assert text.splitlines()[0] == "name,email,phone"
    assert text.endswith("\n") and "\r" not in text
    rows = list(csv.reader(io.StringIO(text)))
    assert rows[1:] == [
        ['Bo "B" Smith', "bo@example.com", "555-0102"],
        ["Lee, Ann", "ann@example.com", ""],
        ["zoe", "zoe@example.com", "555-0101"],
    ]
    assert '"Lee, Ann"' in text


def test_empty_book_has_only_the_header():
    assert AddressBook().to_csv() == "name,email,phone\n"
