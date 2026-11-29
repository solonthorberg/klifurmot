from django.contrib import admin

from .models import Climb, ClimberRoundScore, RoundResult

admin.site.register(RoundResult)
admin.site.register(Climb)
admin.site.register(ClimberRoundScore)
