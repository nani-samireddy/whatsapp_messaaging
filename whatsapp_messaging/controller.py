import frappe
import json
  
# Internal imports
from whatsapp_messaging.utils.message_controller import send_bulk_messages
from whatsapp_messaging.utils import format_phone_number, doc_matches_filters
from whatsapp_messaging.utils.media_controller import process_whatsapp_media
from whatsapp_messaging.utils.config import get_cloud_api_url, get_headers
from whatsapp_messaging.send_security import check_manual_template, require_outbound_enabled, require_send_role
from whatsapp_messaging.template_security import (
	SAFE_SOURCE_TYPES, SENSITIVE_FIELD, TemplateSecurityError, parse_allowed_fields, render_message,
)

def process_scheduled_messages(template_name):
	"""
	Process and finalize scheduled WhatsApp messages based on the template.

	:param template_name: The name of the WhatsApp Message Template.
	"""
	if not template_name:
		return

	template_doc = frappe.get_doc("WhatsApp Message Template", template_name)
	process_template_query(template_doc)

	if template_doc.template_event == "Scheduled":
		# Stop the associated scheduled job and mark template as completed
		scheduled_job_type = frappe.get_doc("Scheduled Job Type", template_doc.schedule_job_type_link)
		scheduled_job_type.stopped = True
		scheduled_job_type.save()

		template_doc.schedule_status = "Completed"
		template_doc.save()

@frappe.whitelist(methods=["POST"])
def wm_handle_on_single_template_trigger(template_name, doctype):
	"""
	Trigger WhatsApp messages for all documents of a given doctype using a template.

	:param template_name: The name of the WhatsApp Message Template.
	:param doctype: The target doctype to apply the template to.
	"""
	require_send_role(bulk=True)
	if not template_name or not doctype:
		frappe.throw("Template and Doctype are required")
	template_doc = frappe.get_doc("WhatsApp Message Template", template_name)
	check_manual_template(template_doc, doctype, bulk=True)
	process_template_query(template_doc, doctype, permission_checked=True)

@frappe.whitelist(methods=["POST"])
def wm_handle_on_custom_trigger(template_name, doctype, docname):
	"""
	Trigger a WhatsApp message for a specific document using the given template.

	:param template_name: The name of the WhatsApp Message Template.
	:param doctype: The target doctype of the document.
	:param docname: The name of the specific document.
	"""
	require_send_role()
	if not template_name or not doctype or not docname:
		frappe.throw("Template, Doctype, and Docname are required")
	template_doc = frappe.get_doc("WhatsApp Message Template", template_name)
	check_manual_template(template_doc, doctype)
	doc = frappe.get_doc(doctype, docname)
	doc.check_permission("read")
	if not doc_matches_filters(doc, template_doc.query_filters):
		frappe.throw("This document does not match the template filters")
	process_template_and_send(doc, template_doc, raise_on_error=True)

def handle_doc_events(doc, event=[]):
	"""Handles WhatsApp messaging events like Create, Update, Delete, etc."""
	try:
		if not doc or not event:
			return

		templates = frappe.get_all("WhatsApp Message Template",
				filters={"template_doctype": doc.doctype, "template_event": ['in', event], "is_single": 0, "disable": 0},
				fields=["name", "template_event", "template_target_field", "query_filters"])
  
		if not templates:
			return

		frappe.enqueue("whatsapp_messaging.controller.process_templates_and_send", doc=doc, templates=templates, enqueue_after_commit=True)
	except Exception as e:
		frappe.log_error(f"Error in handle_doc_events: {str(e)}")

def process_template_query(template_doc, doctype=None, permission_checked=False):
	'''Processes the query filters for a given template document and doctype.'''
	if template_doc.disable:
		return
	if template_doc.template_event == 'Scheduled' and template_doc.schedule_status != "Pending":
		return

	query_filters = json.loads(template_doc.query_filters).get("filters", []) if template_doc.query_filters else []
	target_doctype = doctype or template_doc.template_doctype

	query = frappe.get_list if permission_checked else frappe.get_all
	documents = query(target_doctype, filters=query_filters, fields=["name"], limit_page_length=0)

	for doc in documents:
		source_doc = frappe.get_doc(target_doctype, doc.name)
		if permission_checked:
			source_doc.check_permission("read")
		process_template_and_send(source_doc, template_doc, raise_on_error=permission_checked)

def process_templates_and_send(doc, templates):
	"""Processes multiple templates and sends WhatsApp messages."""
	try:
		for template in templates:
			# Skip if the doc does not satisfy the query filters for the template.
			if not doc_matches_filters(doc=doc, filters=template.query_filters):
				continue
			if template.template_event == "Update Field":
				field_name = template.template_target_field
				# Skip if the field value has not changed.
				previous_doc = doc.get_doc_before_save()
				if previous_doc is None or doc.get(field_name) == previous_doc.get(field_name):
					continue

			process_template_and_send(doc, frappe.get_doc("WhatsApp Message Template", template.name))

	except Exception as e:
		frappe.log_error(f"Error in process_templates_and_send: {str(e)}")


def process_template_and_send(doc, template, raise_on_error=False):
	"""Processes a single template and sends a WhatsApp message."""
	try:
		if not template or not doc or template.disable:
			return
		require_outbound_enabled()
		if template.template_doctype != doc.doctype:
			frappe.throw("The source DocType does not match the WhatsApp template")

		parsed_message = parse_message(template, doc)
		recipients = get_template_recipients(template=template, doc=doc)
		template_type, media_data = "text", {}

		if template.media:
			media_doc = frappe.get_doc("WhatsApp Media", template.media)
			template_type, media_data = process_whatsapp_media(media_doc)

		payload = {
			"messaging_product": "whatsapp",
			"recipient_type": "individual",
			"type": template_type,
		}

		if template_type == "text":
			payload["text"] = {"body": parsed_message}
		else:
			payload[template_type] = media_data[template_type]
			payload[template_type]["caption"] = parsed_message
	
		url = get_cloud_api_url(phone_number_id=template.phone_number_id)
		headers = get_headers(phone_number_id=template.phone_number_id)
		if not url:
			return
		
		send_bulk_messages(recipients=recipients, payload=payload, media_doc_name=template.media, headers=headers, url=url)

	except Exception as e:
		if raise_on_error:
			raise
		frappe.log_error(f"Error in process_template_and_send: {str(e)}")


def get_template_recipients(template, doc):
	"""
	Retrieves recipient phone numbers based on template settings and document values.

	:param template: WhatsApp Message Template document with phone_number_field_name
	                 and a MultiSelect Table field (other_recipients).
	:param doc: The target document from which dynamic fields are evaluated.
	:return: List of unique, formatted phone numbers as strings.
	"""
	recipients = []

	try:
		# Primary recipient from the document (dynamic field)
		if template.phone_number_field_name:
			primary_number = doc.get(template.phone_number_field_name)
			if primary_number:
				recipients.append(primary_number)

		# Static recipients from MultiSelect Table (child table rows)
		for row in template.get("other_recipients", []):
			phone_number = frappe.get_value("Static Recipient", row.static_recipient, "phone_number")
			if phone_number:
				recipients.append(phone_number)
		
		# Format and deduplicate phone numbers
		formatted = [format_phone_number(p) for p in recipients if p]
		return list(set(formatted))

	except Exception as e:
		frappe.log_error(f"Error in get_template_recipients: {str(e)}")
		return []


def parse_message(template, target):
	"""Render approved business fields without loading linked account documents."""
	target.check_permission("read")
	allowed = parse_allowed_fields(template.get("allowed_source_fields"))

	def source_value(fieldname):
		field = target.meta.get_field(fieldname)
		if (
			not field
			or field.fieldtype not in SAFE_SOURCE_TYPES
			or field.hidden
			or field.print_hide
			or SENSITIVE_FIELD.search(fieldname)
			or not target.has_permlevel_access_to(fieldname, df=field, permission_type="read")
		):
			raise TemplateSecurityError("The message references a field that is not readable or approved")
		return target.get(fieldname)

	return render_message(
		template.message_preview,
		source_value,
		{key: template.get(key) for key in ("template_name", "template_button_label")},
		allowed,
	)
