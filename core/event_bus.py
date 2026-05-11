class EventBus:
    _instance = None

    def __new__(cls):
        if not cls._instance:
            cls._instance = super().__new__(cls)
            cls._instance._subscribers = {}
        return cls._instance

    def subscribe(self, event_type, callback):
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)

    def emit(self, event_type, *args, **kwargs):
        for cb in self._subscribers.get(event_type, []):
            cb(*args, **kwargs)

event_bus = EventBus()