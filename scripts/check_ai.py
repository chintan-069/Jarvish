from modules.ai_brain import ai_brain
print('provider=', ai_brain.provider)
print('client_type=', type(ai_brain.client))
print('client_base=', getattr(ai_brain, 'client_base', None))
print('conversation_history_len=', len(ai_brain.conversation_history))
