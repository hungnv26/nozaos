"""NozaOS AI core.

Plain Python with no desktop code in it: settings, the connection to a model
(an online service or another computer on the network), conversation history,
PC check-ups, and the broker every action goes through. The desktop reaches
it over D-Bus (service.py); `nozaos-ai` is the command-line client (cli.py).

Nothing is sent anywhere until the user has set up a provider.
"""

__version__ = "0.1"
