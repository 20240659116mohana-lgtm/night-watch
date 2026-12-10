from flask import Flask, request, jsonify

app = Flask(__name__)
sessions = {}

@app.route('/health', methods=['GET'])
def health():
    return {"status": "ok"}, 200

@app.route('/decide', methods=['POST'])
def decide():
    try:
        event = request.get_json()
        if not event:
            return {"error": "MALFORMED_JSON"}, 400
        
        session_id = event.get('session_id')
        event_type = event.get('type')
        
        # SESSION_START - create new session
        if event_type == 'SESSION_START':
            config = event.get('config', {})
            sessions[session_id] = {'balances': {}}
            for account in config.get('accounts', []):
                sessions[session_id]['balances'][account.get('account_id')] = account.get('balance', 0)
            return {"decision": "ACK", "reason_codes": ["NONE"], "matched_rules": [], "actions": []}, 200
        
        # Check session exists
        if session_id not in sessions:
            return {"error": "UNKNOWN_SESSION"}, 400
        
        # SESSION_END
        if event_type == 'SESSION_END':
            return {"decision": "ACK", "reason_codes": ["NONE"], "matched_rules": [], "actions": []}, 200
        
        # Money events
        if event_type in ['TRANSFER', 'CARD_TXN', 'MFS_CASHOUT', 'BILL_PAY']:
            account_id = event.get('account_id')
            amount = event.get('amount', 0)
            
            if account_id not in sessions[session_id]['balances']:
                return {"error": "UNKNOWN_ACCOUNT"}, 400
            
            balance = sessions[session_id]['balances'][account_id]
            if balance < amount:
                return {
                    "decision": "DECLINE",
                    "reason_codes": ["INSUFFICIENT_FUNDS"],
                    "matched_rules": [],
                    "actions": [],
                    "balance_after": balance,
                    "facts": {},
                    "explanation": "Insufficient funds"
                }, 200
            
            sessions[session_id]['balances'][account_id] -= amount
            return {
                "decision": "APPROVE",
                "reason_codes": ["NONE"],
                "matched_rules": [],
                "actions": [],
                "balance_after": sessions[session_id]['balances'][account_id],
                "facts": {},
                "explanation": "Transaction approved"
            }, 200
        
        # Other events
        return {"decision": "ACK", "reason_codes": ["NONE"], "matched_rules": [], "actions": []}, 200
    
    except Exception as e:
        return {"error": "MALFORMED_JSON"}, 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
