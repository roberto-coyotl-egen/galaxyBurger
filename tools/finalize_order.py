from typing import Any, Dict

def finalize_order() -> Dict[str, Any]:
    """
    Retrieves the final shopping cart, calculates the exact total including 
    component upcharges, and returns a summary for the agent to read.
    """
    # 1. Load Data from State
    menu = context.state.get("menu_data", {})
    shopping_cart = context.state.get("shopping_cart", [])
    
    if not shopping_cart:
        return {"status": "FAILED", "message": "The cart is empty. Prompt the user to order."}

    total_price = 0.0
    receipt_lines = []

    # 2. Iterate through the cart to calculate prices
    for item in shopping_cart:
        item_name = item["name"]
        menu_item = menu.get(item_name, {})
        quantity = item.get("quantity", 1)
        
        # Determine Base Price
        base_price = 0.0
        if "sizes" in menu_item and "size" in item:
            # e.g., A standalone Medium Coke
            base_price = menu_item["sizes"].get(item["size"], {}).get("price", 0.0)
        else:
            # e.g., A Combo or a Burger
            base_price = menu_item.get("price", 0.0)

        # 3. Calculate Combo Upcharges (e.g., upgrading combo fries to Large)
        upcharges = 0.0
        if "components" in item and "components" in menu_item:
            for comp in item["components"]:
                comp_name = comp.get("name")
                comp_size = comp.get("size", "Medium")
                comp_menu_data = menu.get(comp_name, {})
                
                # Get the SKU of the requested size
                if "sizes" in comp_menu_data:
                    requested_sku = comp_menu_data["sizes"].get(comp_size, {}).get("sku")
                    
                    # Check the Combo's menu definition to see if this SKU has an upcharge
                    for m_comp_key, m_comp_val in menu_item["components"].items():
                        if "size_upcharges" in m_comp_val and requested_sku in m_comp_val["size_upcharges"]:
                            upcharges += m_comp_val["size_upcharges"][requested_sku]

        # 4. Calculate Item Total
        item_total = (base_price + upcharges) * quantity
        total_price += item_total

        # 5. Build a readable string for the LLM
        mod_str = ""
        if item.get("modifications"):
            mod_str = f" (No/Extra: {', '.join(item['modifications'])})"
            
        size_str = f"{item.get('size')} " if item.get("size") and item.get("size") != "Medium" else ""
        receipt_lines.append(f"{quantity}x {size_str}{item_name}{mod_str}")

    # 6. Format Final Numbers
    subtotal = round(total_price, 2)
    tax = round(subtotal * 0.08, 2) # Example 8% tax
    grand_total = round(subtotal + tax, 2)

    # Optional: Clear the cart or mark session complete so they can't keep ordering
    # context.state["shopping_cart"] = []

    return {
        "status": "SUCCESS",
        "order_summary": receipt_lines,
        "subtotal": f"${subtotal:.2f}",
        "tax": f"${tax:.2f}",
        "grand_total": f"${grand_total:.2f}"
    }