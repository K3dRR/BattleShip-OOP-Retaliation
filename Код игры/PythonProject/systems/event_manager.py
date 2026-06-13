import random
from enums import EventType, PacketType


class PseudoRandomizer:
    def __init__(self, c=0.055):
        self.c = c
        self.current_chance = c

    def roll(self) -> bool:
        if random.random() < self.current_chance:
            self.current_chance = self.c
            return True
        else:
            self.current_chance += self.c
            return False


class EventManager:
    def __init__(self, controller):
        self.controller = controller
        self.prd = PseudoRandomizer(c=0.055)
        self.turn_counter = 0

    def check_turn_events(self):
        self.turn_counter += 1

        if not self.controller.is_server:
            return

        if self.turn_counter % 2 != 0:
            if self.prd.roll():
                self.trigger_random_event()

    def trigger_random_event(self):
        events = [EventType.MINE.value, EventType.DRIFT.value]
        event_name = random.choice(events)

        packet = {"type": PacketType.RANDOM_EVENT.value, "name": event_name}

        self.controller.handle_random_event(packet)
        self.controller.network.send_data(packet)