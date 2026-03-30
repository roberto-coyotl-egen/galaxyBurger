import uuid
from typing import Any, List, Dict, Optional

def process_cart_actions(actions: List[Dict[str, Any]]) -> Dict[str, Any]:
    # 1. Load context
    menu = context.state.get("menu_data", {})
    shopping_cart = context.state.get("shopping_cart", [])
    if "id_counter" not in context.state:
        context.state["id_counter"] = 1
    
    for action in actions:
        a_type = action.get("action_type")
        item_name = action.get("item_name")
        
        # --- ADD LOGIC ---
        if a_type == "add":
            menu_item = menu.get(item_name)
            if not menu_item: continue

            item_id = f"item_{context.state['id_counter']}"
            context.state["id_counter"] += 1

            cart_entry = {
                "item_id": item_id,
                "name": item_name,
                "type": menu_item["type"],
                "quantity": action.get("quantity", 1),
                "modifications": action.get("modifications", []),
                "components": []
            }

            # Size/SKU Mapping
            if "sizes" in menu_item:
                size = action.get("size", "Medium")
                size_data = menu_item["sizes"].get(size, menu_item["sizes"].get("Medium"))
                cart_entry["size"] = size
                cart_entry["sku"] = size_data["sku"]
            else:
                cart_entry["sku"] = menu_item.get("sku")

            # Handle Combos & Meals
            if menu_item["type"] in ["combo", "meal"]:
                required = list(menu_item.get("components", {}).keys()) or list(menu_item.get("requires", []))
                
                # BUG FIX #1: Auto-resolve the main item
                if "burger" in required: required.remove("burger")
                if "main" in required: required.remove("main")

                # Check for components provided in this ADD action
                for pc in action.get("components", []):
                    comp_info = menu.get(pc.get("item_name"))
                    if comp_info:
                        c_type = comp_info.get("type")
                        if c_type in required:
                            required.remove(c_type)
                        cart_entry["components"].append({
                            "name": pc.get("item_name"),
                            "size": pc.get("size", "Medium"),
                            "modifications": pc.get("modifications", [])
                        })
                cart_entry["missing_components"] = required

            shopping_cart.append(cart_entry)

        # --- UPDATE LOGIC ---
        elif a_type == "update":
            raw_id = action.get("target_item_id")
            if isinstance(raw_id, float) or isinstance(raw_id, int):
                target_id = f"item_{int(raw_id)}"
            else:
                target_id = raw_id

            target_item = next((i for i in shopping_cart if i["item_id"] == target_id), shopping_cart[-1] if shopping_cart else None)
            
            if target_item:
                if "size" in action: 
                    target_item["size"] = action["size"]
                if "quantity" in action: 
                    target_item["quantity"] = action["quantity"]
                if "modifications" in action: 
                    target_item["modifications"].extend(action["modifications"])
                
                # BUG FIX #2: Process new components during an UPDATE action
                if "components" in action:
                    for pc in action["components"]:
                        comp_info = menu.get(pc.get("item_name"))
                        if comp_info:
                            c_type = comp_info.get("type")
                            
                            if "missing_components" in target_item and c_type in target_item["missing_components"]:
                                target_item["missing_components"].remove(c_type)
                            
                            target_item.setdefault("components", []).append({
                                "name": pc.get("item_name"),
                                "size": pc.get("size", "Medium"),
                                "modifications": pc.get("modifications", [])
                            })

        # --- REMOVE LOGIC ---
        elif a_type == "remove":
            target_id = action.get("target_item_id")
            shopping_cart = [i for i in shopping_cart if i["item_id"] != target_id]

    # Update State
    context.state["shopping_cart"] = shopping_cart
    
    incomplete = [{"id": i["item_id"], "name": i["name"], "missing": i["missing_components"]} 
                  for i in shopping_cart if i.get("missing_components")]

    return {
        "status": "SUCCESS",
        "incomplete_items": incomplete
    }