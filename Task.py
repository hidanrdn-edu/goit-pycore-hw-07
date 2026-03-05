from collections import UserDict
from datetime import datetime, timedelta
import re

class Field:
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)

class Name(Field):
    def __init__(self, value):
        super().__init__(value)
    
    def __str__(self):
        return f"Contact name: {self.value.capitalize()}"
    

class Phone(Field):
    def __init__(self, value):
        super().__init__(self.normalize_phone(value))

    @staticmethod
    def normalize_phone(phone_number):
        if not isinstance(phone_number, str):
            phone_number = '' if phone_number is None else str(phone_number)

        cleaned = phone_number.strip()
        has_plus = cleaned.startswith('+')
        digits = re.sub(r"\D", "", cleaned)

        if len(digits) < 10:
            raise ValueError("Phone number must contain at least 10 digits.")

        if not digits:
            raise ValueError("Phone number must contain digits.")

        if has_plus:
            return '+' + digits

        if digits.startswith('380'):
            return '+' + digits

        return '+38' + digits
    
class Birthday(Field):
    def __init__(self, value):
        try:
            if isinstance(value, str):
                if re.match(r"\d{2}\.\d{2}\.\d{4}", value):
                    day, month, year = map(int, value.split('.'))
                    self.value = f"{day:02d}.{month:02d}.{year}"
                else:
                    raise ValueError("Invalid date format. Use DD.MM.YYYY")
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")

   
    

class Record:
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    
    def add_birthday(self, birthday):
        self.birthday = Birthday(birthday) 

    def add_phone(self, phone):
        self.phones.append(Phone(phone))

    def remove_phone(self, phone):
        self.phones = [p for p in self.phones if p.value != phone]

    def edit_phone(self, old_phone, new_phone):
        for p in self.phones:
            if p.value == Phone.normalize_phone(old_phone):
                p.value = Phone.normalize_phone(new_phone)
                return True
        return False

    def find_phone(self, phone):
        normalized_phone = Phone.normalize_phone(phone)
        if any(p.value == normalized_phone for p in self.phones):
            return normalized_phone

    def __str__(self):
        return f"Contact name: {self.name.value}, phones: {'; '.join(p.value for p in self.phones)}"

class AddressBook(UserDict):
    def add_record(self, record):
        self.data[record.name.value] = record

    def find(self, name):
        return self.data.get(name)
    
    def delete(self, name):
        if name in self.data:
            del self.data[name]

    def get_upcoming_birthdays(self):
        today = datetime.today().date()
        upcoming_birthdays = []
        
        for record in self.data.values():
            if record.birthday is None:
                continue

            birthday_str = record.birthday.value
            day, month, year = map(int, birthday_str.split('.'))
            birthday_date = datetime(year, month, day).date()

            birthday_this_year = birthday_date.replace(year=today.year)

            if birthday_this_year < today:
                birthday_this_year = birthday_date.replace(year=today.year + 1)

            days_until_birthday = (birthday_this_year - today).days
            
            if 0 <= days_until_birthday <= 7:
                congratulation_date = birthday_this_year
                
                if birthday_this_year.weekday() == 5:  
                    congratulation_date = birthday_this_year + timedelta(days=2)
                elif birthday_this_year.weekday() == 6:  
                    congratulation_date = birthday_this_year + timedelta(days=1)
                
                upcoming_birthdays.append({
                    "name": record.name.value,
                    "congratulation_date": congratulation_date.strftime("%d.%m.%Y")
                })
        
        return upcoming_birthdays


def input_error(func):
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return f"Error: {e}"
        except IndexError:
            return "Error: insufficient arguments provided"
        except KeyError:
            return "Error: contact not found"
        except Exception as e:
            return f"Error: {e}"
    return inner


def parse_input(user_input):
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, *args


@input_error
def add_contact(args, book: AddressBook):
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message


@input_error
def change_contact(args, book: AddressBook):
    if len(args) < 3:
        return "Error: provide name, old phone and new phone"
    name, old_phone, new_phone = args[0], args[1], args[2]
    record = book.find(name)
    if record is None:
        return "Contact not found."
    if record.edit_phone(old_phone, new_phone):
        return "Contact updated."
    else:
        return "Old phone not found."


@input_error
def show_phone(args, book: AddressBook):
    if len(args) < 1:
        return "Error: provide name"
    name = args[0]
    record = book.find(name)
    if record is None:
        return "Contact not found."
    return f"{record.name.value}: {'; '.join(p.value for p in record.phones)}"


@input_error
def show_all(book: AddressBook):
    if not book.data:
        return "No contacts found."
    result = []
    for record in book.data.values():
        birthday_info = f", birthday: {record.birthday.value}" if record.birthday else ""
        result.append(f"{record.name.value}: {'; '.join(p.value for p in record.phones)}{birthday_info}")
    return "\n".join(result)


@input_error
def add_birthday(args, book: AddressBook):
    if len(args) < 2:
        return "Error: provide name and birthday (DD.MM.YYYY)"
    name, birthday = args[0], args[1]
    record = book.find(name)
    if record is None:
        return "Contact not found."
    record.add_birthday(birthday)
    return "Birthday added."


@input_error
def show_birthday(args, book: AddressBook):
    if len(args) < 1:
        return "Error: provide name"
    name = args[0]
    record = book.find(name)
    if record is None:
        return "Contact not found."
    if record.birthday is None:
        return "Birthday not set for this contact."
    return f"{record.name.value}'s birthday: {record.birthday.value}"


@input_error
def birthdays(args, book: AddressBook):
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays in the next week."
    result = ["Upcoming birthdays:"]
    for item in upcoming:
        result.append(f"{item['name']}: {item['congratulation_date']}")
    return "\n".join(result)


def main():
    book = AddressBook()
    print("Welcome to the assistant bot!")
    while True:
        user_input = input("Enter a command: ")
        command, *args = parse_input(user_input)
        
        if not command:
            print("Invalid command.")
            continue

        if command in ["close", "exit"]:
            print("Good bye!")
            break

        elif command == "hello":
            print("How can I help you?")

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_contact(args, book))

        elif command == "phone":
            print(show_phone(args, book))

        elif command == "all":
            print(show_all(book))

        elif command == "add-birthday":
            print(add_birthday(args, book))

        elif command == "show-birthday":
            print(show_birthday(args, book))

        elif command == "birthdays":
            print(birthdays(args, book))

        else:
            print("Invalid command.")


if __name__ == "__main__":
    main()