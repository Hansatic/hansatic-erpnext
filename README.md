# Hansatic Load Planner for ERPNext

Adds a **Plan load** button to Quotations, Sales Orders and Delivery Notes. It sends the
item lines (quantities, dimensions, weights) to [Hansatic](https://hansatic.com), which packs
them into a truck, van or container in 3D. The saved plan link and a summary are stored on the
document in a **Load Plan** section, with a comment in the timeline.

## Install

```
bench get-app https://github.com/Hansatic/hansatic-erpnext
bench --site your.site install-app hansatic_load_plan
```

## Setup

ERPNext has no standard length, width and height fields on Item. The app looks for
`custom_length` / `custom_width` / `custom_height` (and a few other common names). If yours
are called something else, set them in **Hansatic Settings**, with their unit.

Weights come from the Item's *Weight Per Unit* and *Weight UOM*.

Support: contact@hansatic.com

## License

MIT. See license.txt.
