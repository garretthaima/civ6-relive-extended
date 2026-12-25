-- Count dates from the start era's Year instead of 4000 BC.
UPDATE DomainValues SET Value = 'CALENDAR_STANDARD_FROM_START_ERA' WHERE Domain = 'StandardCalendars';
UPDATE Parameters SET DefaultValue = 'CALENDAR_STANDARD_FROM_START_ERA' WHERE ParameterId = 'GameCalendar';
