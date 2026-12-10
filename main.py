from flask import Flask, request, jsonify
import json

app = Flask(__name__)

# Session state store
sessions = {}

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return {"status": "ok"}, 200

@app.route('/decide', methods=['POST'])
def decide():
    """Main decision endpoint"""
    try:
        event = request.get_json()
        
        # Validate JSON
        if not event:
            return {"error": "MALFORMED_JSON"}, 400
        
        # Get required fields
        session_id = event.get('session_id')
        seq = event.get('seq')
        event_type = event.get('type')
        
        # Check if session exists
        if session_id not in sessions:
            return {"error": "UNKNOWN_SESSION"}, 400
        
        # Handle SESSION_START
        if event_type == 'SESSION_START':
            config = event.get('config', {})
            sessions[session_id] = {
                'events': {},
                'balances': {},
                'rules': config.get('rules', {}),
                'accounts': config.get('accounts', []),
                'holds': {}
            }
            
            # Initialize balances
            for account in config.get('accounts', []):
                account_id = account.get('account_id')
                balance = account.get('balance', 0)
                sessions[session_id]['balances'][account_id] = balance
            
            return {
                "decision": "ACK",
                "reason_codes": ["NONE"],
                "matched_rules": [],
                "actions": []
            }, 200
        
        # Handle SESSION_END
        elif event_type == 'SESSION_END':
            return {
                "decision": "ACK",
                "reason_codes": ["NONE"],
                "matched_rules": [],
                "actions": []
            }, 200
        
        # Handle money-out events
        elif event_type in ['TRANSFER', 'CARD_TXN', 'MFS_CASHOUT', 'BILL_PAY']:
            account_id = event.get('account_id')
            amount = event.get('amount', 0)
            
            # Check if account exists
            if account_id not in sessions[session_id]['balances']:
                return {"error": "UNKNOWN_ACCOUNT"}, 400
            
            current_balance = sessions[session_id]['balances'][account_id]
            
            # Check if sufficient funds
            if current_balance < amount:
                return {
                    "decision": "DECLINE",
                    "reason_codes": ["INSUFFICIENT_FUNDS"],
                    "matched_rules": [],
                    "actions": [],
                    "balance_after": current_balance,
                    "facts": {},
                    "explanation": "Insufficient funds in account"
                }, 200
            
            # For now, APPROVE all valid transactions
            sessions[session_id]['balances'][account_id] -= amount
            new_balance = sessions[session_id]['balances'][account_id]
            
            return {
                "decision": "APPROVE",
                "reason_codes": ["NONE"],
                "matched_rules": [],
                "actions": [],
                "balance_after": new_balance,
                "facts": {},
                "explanation": "Transaction approved"
            }, 200
        
        # Handle non-money events
        else:
            return {
                "decision": "ACK",
                "reason_codes": ["NONE"],
                "matched_rules": [],
                "actions": []
            }, 200
    
    except Exception as e:
        print(f"Error: {str(e)}")
        return {"error": "MALFORMED_JSON"}, 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)