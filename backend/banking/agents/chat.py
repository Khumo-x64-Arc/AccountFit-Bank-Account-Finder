"""One turn of a conversation, with safeguards on both sides. Shared by both agents."""
import logging

from django.db import transaction
from django.utils import timezone

from ..models import Conversation, Message
from . import guard, insights
from .accounts import AccountAgent
from .insights import InsightsAgent

log = logging.getLogger(__name__)

AGENTS = {Conversation.Kind.ACCOUNTS: AccountAgent, Conversation.Kind.INSIGHTS: InsightsAgent}
REMEMBER = 12  # earlier messages sent with each new one
HIDDEN = "This message was stopped by our safeguards, so we didn't keep it."
PRIVATE = "We didn't keep this message, to protect your privacy."


def used_today(user):
    start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    return Message.objects.filter(conversation__user=user, role=Message.Role.USER, created_at__gte=start).count()


def send(user, kind, text, conversation=None):
    """Answer `text` and save both messages. Nothing is saved if Groq can't answer (llm.Unavailable)."""
    question = guard.hide_personal_numbers(text)
    blocked = guard.screen(question)
    results, facts = None, conversation.facts if conversation else {}
    if blocked:
        answer = guard.SUPPORT if blocked == "self_harm" else guard.BLOCKED
    else:
        earlier = list(conversation.messages.filter(blocked="").order_by("-id")[:REMEMBER])[::-1] if conversation else []
        agent = AGENTS[kind](user, facts)
        answer = agent.reply([{"role": m.role, "content": m.content} for m in earlier], question)
        if guard.screen(answer):
            log.warning("Chat answer stopped by the safeguards")
            answer = guard.BLOCKED
        else:
            results, facts = agent.results, agent.facts
    with transaction.atomic():
        if conversation is None:
            conversation = Conversation(user=user, kind=kind, title="New chat" if blocked else question[:60])
        elif conversation.title == "New chat" and not blocked:
            conversation.title = question[:60]
        conversation.facts = facts
        conversation.save()
        # A blocked message isn't kept, only the reason. It's also left out of what the model sees later.
        Message.objects.create(conversation=conversation, role=Message.Role.USER, content=question if not blocked else PRIVATE if blocked == "self_harm" else HIDDEN, blocked=blocked or "", topic="" if blocked else insights.topic_of(question))
        Message.objects.create(conversation=conversation, role=Message.Role.ASSISTANT, content=answer, blocked=blocked or "", results=results)
    return conversation
