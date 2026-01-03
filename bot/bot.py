import os
import re
import time
import uuid
from datetime import datetime

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.db import models, transaction
from django.utils import timezone
from telebot import TeleBot
from telebot.types import (
    CallbackQuery,
    ChatJoinRequest,
    ChatMember,
    ChatMemberUpdated,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)

from app.models import Grade, Package, Payment, PaymentMethod
from auth.models import Device
from bot.models import (
    BotUserSession,
    Channel,
    Contact,
    PackageChannel,
    PasswordResetToken,
    SystemMessage,
)

User = get_user_model()

token = settings.BOT_TOKEN
bot = TeleBot(token, parse_mode="HTML", threaded=False)


def get_or_create_session(tg_id, chat_id):
    """Get or create a bot user session"""
    session, created = BotUserSession.objects.get_or_create(
        tg_id=tg_id, defaults={"chat_id": chat_id}
    )
    if not created:
        session.chat_id = chat_id
        session.save()
    return session


def clear_session(tg_id):
    """Clear user session data"""
    try:
        session = BotUserSession.objects.get(tg_id=tg_id)
        session.current_step = None
        session.registration_data = {}
        session.save()
    except BotUserSession.DoesNotExist:
        pass


@bot.message_handler(commands=["start"])
def start_handler(message: Message):
    """Handle /start command"""
    tg_id = message.from_user.id
    chat_id = message.chat.id
    first_name = message.from_user.first_name or "User"

    # Check if user exists
    try:
        contact = Contact.objects.get(tg_id=tg_id)
        user = User.objects.get(phone_number=contact.phone_number)

        # User is registered, show main menu
        welcome_msg = SystemMessage.get_message("start")
        if welcome_msg == "Message for start not found":
            welcome_msg = (
                f"Welcome back, {first_name}! 👋\n\nWhat would you like to do?"
            )

        keyboard = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        keyboard.add(
            KeyboardButton("📦 Packages"),
            KeyboardButton("💳 Payment Status"),
            KeyboardButton("🔗 Channel Links"),
            KeyboardButton("🔄 Change Grade"),
            KeyboardButton("🔐 Reset Password"),
            KeyboardButton("ℹ️ Help"),
        )

        bot.send_message(chat_id, welcome_msg, reply_markup=keyboard)

    except (Contact.DoesNotExist, User.DoesNotExist):
        # User not registered, start registration
        welcome_msg = SystemMessage.get_message("start")
        if welcome_msg == "Message for start not found":
            welcome_msg = (
                f"Welcome, {first_name}! 👋\n\nTo get started, please register with us."
            )

        keyboard = InlineKeyboardMarkup()
        keyboard.add(InlineKeyboardButton("📝 Register Now", callback_data="register"))

        bot.send_message(chat_id, welcome_msg, reply_markup=keyboard)


@bot.chat_join_request_handler(func=lambda msg: True)
def auto_approve_chat_join_request(request: ChatJoinRequest):
    print("Approving automatically!!!", request.chat.id)
    tg_user = request.from_user
    con = Contact.objects.filter(tg_id=tg_user.id).first()
    channel = Channel.objects.filter(chat_id=request.chat.id).first()

    # Check if this channel is part of a package
    if not channel:
        return

    package_channels = PackageChannel.objects.filter(channel=channel)
    if not package_channels.exists():
        return

    # If channel is part of a package, check if user has successfully paid
    if not con or not con.phone_number:
        return

    try:
        user = User.objects.get(phone_number=con.phone_number)

        # Get all packages that include this channel
        packages_with_channel = {pc.package for pc in package_channels}

        # Check if user has successfully paid for any of these packages
        successful_payments = Payment.objects.filter(
            user=user, successful=True, package__in=packages_with_channel
        )

        if successful_payments.exists():
            # User has successfully paid for a package that includes this channel
            bot.approve_chat_join_request(request.chat.id, request.from_user.id)
            print(
                f"Approved join request for user {tg_user.id} to channel {request.chat.id}"
            )
    except User.DoesNotExist:
        # User not found, don't approve
        pass


@bot.callback_query_handler(func=lambda call: call.data == "register")
def register_callback(call: CallbackQuery):
    """Start registration process"""
    tg_id = call.from_user.id
    chat_id = call.message.chat.id

    session = get_or_create_session(tg_id, chat_id)
    session.current_step = "register_contact"
    session.registration_data = {"username": call.from_user.username}
    session.save()

    bot.answer_callback_query(call.id)

    # Create keyboard with contact sharing button
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    keyboard.add(KeyboardButton("📱 Share Contact", request_contact=True))

    bot.send_message(
        chat_id,
        "📝 <b>Registration</b>\n\n"
        "Please share your contact information by clicking the button below:",
        reply_markup=keyboard,
    )


@bot.message_handler(content_types=["contact"])
def handle_contact(message: Message):
    """Handle contact sharing during registration"""
    tg_id = message.from_user.id
    chat_id = message.chat.id

    try:
        session = BotUserSession.objects.get(tg_id=tg_id)
        if session.current_step != "register_contact":
            return

        contact_info = message.contact
        data = session.registration_data

        # Extract phone number (remove + if present)
        phone_number = contact_info.phone_number
        if phone_number.startswith("+"):
            phone_number = phone_number[1:]

        # Validate phone number format (should be 9 digits starting with 7 or 9)
        # Telegram contact might include country code, so we need to handle it
        # Ethiopian numbers: +251 9XXXXXXXX or +251 7XXXXXXXX
        # Remove country code if present
        if phone_number.startswith("251"):
            phone_number = phone_number[3:]  # Remove 251 country code

        # Validate format
        phone_pattern = re.compile(r"^(7|9)\d{8}$")
        if not phone_pattern.match(phone_number):
            bot.send_message(
                chat_id,
                "❌ Invalid phone number format.\n\n"
                "The phone number must be in Ethiopian format:\n"
                "<code>7XXXXXXXX</code> or <code>9XXXXXXXX</code>\n\n"
                "Please try sharing your contact again or contact support.",
            )
            return

        # Check if phone number already exists (user registered via app)
        existing_user = User.objects.filter(phone_number=phone_number).first()
        if existing_user:
            # User exists, will link account instead of creating new one
            data["user_exists"] = True
            data["phone_number"] = phone_number
            # Use existing user's name or contact info
            data["first_name"] = (
                existing_user.first_name
                or contact_info.first_name
                or message.from_user.first_name
                or "User"
            )
            data["last_name"] = (
                existing_user.last_name
                or contact_info.last_name
                or message.from_user.last_name
            )
        else:
            # New user registration
            data["user_exists"] = False
            data["phone_number"] = phone_number
            data["first_name"] = (
                contact_info.first_name or message.from_user.first_name or "User"
            )
            data["last_name"] = contact_info.last_name or message.from_user.last_name

        session.registration_data = data
        session.current_step = "register_grade"
        session.save()

        # Remove keyboard
        remove_keyboard = ReplyKeyboardMarkup(resize_keyboard=True)

        # Show grade selection
        grades = Grade.objects.filter(is_active=True)
        if not grades.exists():
            bot.send_message(
                chat_id,
                "❌ No active grades available. Please contact support.",
                reply_markup=remove_keyboard,
            )
            clear_session(tg_id)
            return

        keyboard = InlineKeyboardMarkup(row_width=1)
        for grade in grades:
            keyboard.add(
                InlineKeyboardButton(
                    grade.name, callback_data=f"select_grade_{grade.id}"
                )
            )

        bot.send_message(
            chat_id,
            f"✅ Contact received!\n\n"
            f"Name: <b>{data['first_name']}</b>\n"
            f"Phone: <code>{phone_number}</code>\n\n"
            f"Please select your <b>grade</b>:",
            reply_markup=keyboard,
        )

    except BotUserSession.DoesNotExist:
        bot.send_message(chat_id, "❌ Session expired. Please start over with /start")
    except Exception as e:
        bot.send_message(
            chat_id, f"❌ An error occurred: {str(e)}. Please try again with /start"
        )


@bot.message_handler(func=lambda m: True)
def message_handler(message: Message):
    """Handle all text messages"""
    tg_id = message.from_user.id
    chat_id = message.chat.id

    # Skip if it's a contact (handled separately)
    if message.contact:
        return

    text = message.text.strip() if message.text else ""

    # Check if user has an active session
    try:
        session = BotUserSession.objects.get(tg_id=tg_id)
        current_step = session.current_step
    except BotUserSession.DoesNotExist:
        current_step = None

    # Handle registration flow (but not contact step - that's handled separately)
    if (
        current_step
        and current_step.startswith("register")
        and current_step != "register_contact"
    ):
        handle_registration(message, session)
        return

    # If user is in contact registration step but sent text, remind them
    if current_step == "register_contact":
        keyboard = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
        keyboard.add(KeyboardButton("📱 Share Contact", request_contact=True))
        bot.send_message(
            chat_id,
            "📱 Please use the button below to share your contact information:",
            reply_markup=keyboard,
        )
        return

    # Handle password reset flow
    if current_step and current_step.startswith("reset_password"):
        handle_password_reset(message, session)
        return

    # Handle main menu commands
    if text == "📦 Packages":
        show_packages(message)
    elif text == "💳 Payment Status":
        show_payment_status(message)
    elif text == "🔗 Channel Links":
        send_channel_links(message)
    elif text == "🔄 Change Grade":
        start_change_grade(message)
    elif text == "🔐 Reset Password":
        start_password_reset(message)
    elif text == "ℹ️ Help":
        show_help(message)
    else:
        # Check if user is registered
        try:
            contact = Contact.objects.get(tg_id=tg_id)
            bot.send_message(
                chat_id,
                "I didn't understand that. Please use the menu buttons or /start command.",
            )
        except Contact.DoesNotExist:
            # User not registered, prompt to register
            keyboard = InlineKeyboardMarkup()
            keyboard.add(
                InlineKeyboardButton("📝 Register Now", callback_data="register")
            )
            bot.send_message(
                chat_id,
                "You need to register first. Click the button below to start registration.",
                reply_markup=keyboard,
            )


def handle_registration(message: Message, session: BotUserSession):
    """Handle registration flow step by step"""
    tg_id = message.from_user.id
    chat_id = message.chat.id
    text = message.text.strip()
    step = session.current_step
    data = session.registration_data

    # Contact sharing is handled separately in handle_contact
    # This function now only handles password step
    if step == "register_password":
        if len(text) < 6:
            bot.send_message(
                chat_id, "❌ Password must be at least 6 characters. Please try again:"
            )
            return

        data["password"] = text
        session.registration_data = data
        session.save()

        # Complete registration
        complete_registration(tg_id, chat_id, data)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("select_grade_")
    and not call.data.startswith("select_grade_change_")
)
def select_grade_callback(call: CallbackQuery):
    """Handle grade selection during registration"""
    tg_id = call.from_user.id
    chat_id = call.message.chat.id

    try:
        session = BotUserSession.objects.get(tg_id=tg_id)
        if session.current_step != "register_grade":
            bot.answer_callback_query(call.id, "Invalid step")
            return

        grade_id = int(call.data.split("_")[-1])
        grade = Grade.objects.get(id=grade_id, is_active=True)

        data = session.registration_data
        data["grade_id"] = grade_id
        session.registration_data = data

        # If user already exists (registered via app), skip password and complete registration
        if data.get("user_exists", False):
            session.current_step = None
            session.save()
            bot.answer_callback_query(call.id)
            # Complete registration without password
            complete_registration(tg_id, chat_id, data)
        else:
            # New user, need to create password
            session.current_step = "register_password"
            session.save()
            bot.answer_callback_query(call.id)
            bot.send_message(
                chat_id,
                f"✅ Grade selected: <b>{grade.name}</b>\n\n"
                "Now, please create a <b>password</b> (at least 6 characters):",
            )
    except (BotUserSession.DoesNotExist, Grade.DoesNotExist, ValueError):
        bot.answer_callback_query(call.id, "Error occurred")
        bot.send_message(chat_id, "❌ An error occurred. Please start over with /start")


def complete_registration(tg_id, chat_id, data):
    """Complete user registration or link to existing account"""
    try:
        with transaction.atomic():
            user_exists = data.get("user_exists", False)

            if user_exists:
                # Link to existing user account (registered via app)
                user = User.objects.get(phone_number=data["phone_number"])

                # Update user info if needed (use contact info if more complete)
                if not user.first_name or (
                    data.get("first_name")
                    and len(data["first_name"]) > len(user.first_name or "")
                ):
                    user.first_name = data["first_name"]
                if not user.last_name and data.get("last_name"):
                    user.last_name = data["last_name"]
                user.save()

                message_type = "linked"
            else:
                # Create new user
                user = User.objects.create_user(
                    phone_number=data["phone_number"],
                    first_name=data["first_name"],
                    last_name=data.get("last_name"),
                    password=data["password"],
                )
                message_type = "registered"

            # Add grade
            grade = Grade.objects.get(id=data["grade_id"])
            if grade not in user.grades.all():
                user.grades.add(grade)

            # Get username from session or try to get from chat
            username = data.get("username")
            if not username:
                try:
                    chat_member = bot.get_chat_member(chat_id, tg_id)
                    username = chat_member.user.username if chat_member.user else None
                except:
                    username = None

            # Create or update contact
            contact, created = Contact.objects.get_or_create(
                tg_id=tg_id,
                defaults={
                    "chat_id": chat_id,
                    "phone_number": user.phone_number,
                    "username": username,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "grade": grade,
                },
            )

            # Update contact if it already exists
            if not created:
                contact.chat_id = chat_id
                contact.phone_number = user.phone_number
                contact.username = username
                contact.first_name = user.first_name
                contact.last_name = user.last_name
                contact.grade = grade
                contact.save()

            # Clear session
            clear_session(tg_id)

            # Send success message
            if message_type == "linked":
                success_msg = (
                    f"✅ <b>Account Linked Successfully!</b>\n\n"
                    f"Welcome back, {user.first_name}!\n\n"
                    f"Your Telegram account has been linked to your existing account.\n"
                    f"You have been added to <b>{grade.name}</b>.\n\n"
                    f"Use the menu below to explore our services."
                )
            else:
                success_msg = SystemMessage.get_message("registration_success")
                if success_msg == "Message for registration_success not found":
                    success_msg = (
                        f"✅ <b>Registration Successful!</b>\n\n"
                        f"Welcome, {user.first_name}!\n\n"
                        f"You have been registered for <b>{grade.name}</b>.\n\n"
                        f"Use the menu below to explore our services."
                    )

            keyboard = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
            keyboard.add(
                KeyboardButton("📦 Packages"),
                KeyboardButton("💳 Payment Status"),
                KeyboardButton("🔗 Channel Links"),
                KeyboardButton("🔄 Change Grade"),
                KeyboardButton("🔐 Reset Password"),
                KeyboardButton("ℹ️ Help"),
            )

            bot.send_message(chat_id, success_msg, reply_markup=keyboard)

    except Exception as e:
        error_msg = SystemMessage.get_message("registration_failed")
        if error_msg == "Message for registration_failed not found":
            error_msg = f"❌ Registration failed. Please try again or contact support.\n\nError: {str(e)}"
        bot.send_message(chat_id, error_msg)
        clear_session(tg_id)


def show_packages(message: Message):
    """Show available packages"""
    tg_id = message.from_user.id
    chat_id = message.chat.id

    try:
        contact = Contact.objects.get(tg_id=tg_id)
        user = User.objects.get(phone_number=contact.phone_number)

        # Get packages for user's grades
        user_grades = user.grades.all()
        packages = (
            Package.objects.filter(is_active=True)
            .filter(models.Q(grade__in=user_grades) | models.Q(grade__isnull=True))
            .distinct()
        )

        if not packages.exists():
            bot.send_message(chat_id, "📦 No packages available at the moment.")
            return

        text = "📦 <b>Available Packages</b>\n\n"
        keyboard = InlineKeyboardMarkup(row_width=1)

        for package in packages:
            text += f"<b>{package.name}</b>\n"
            text += f"💰 Price: {package.price} ETB\n"
            text += f"📅 Duration: {package.duration_days} days\n"
            text += f"📝 {package.description[:100]}...\n\n"

            keyboard.add(
                InlineKeyboardButton(
                    f"💳 Pay for {package.name}",
                    callback_data=f"pay_package_{package.id}",
                )
            )

        bot.send_message(chat_id, text, reply_markup=keyboard)

    except (Contact.DoesNotExist, User.DoesNotExist):
        bot.send_message(
            chat_id, "❌ You need to register first. Use /start to register."
        )


@bot.callback_query_handler(func=lambda call: call.data.startswith("pay_package_"))
def pay_package_callback(call: CallbackQuery):
    """Handle package payment selection"""
    tg_id = call.from_user.id
    chat_id = call.message.chat.id

    try:
        package_id = int(call.data.split("_")[-1])
        package = Package.objects.get(id=package_id, is_active=True)

        contact = Contact.objects.get(tg_id=tg_id)
        user = User.objects.get(phone_number=contact.phone_number)

        # Show payment methods
        payment_methods = PaymentMethod.objects.filter(is_active=True)

        if not payment_methods.exists():
            bot.answer_callback_query(call.id, "No payment methods available")
            bot.send_message(
                chat_id, "❌ No payment methods available. Please contact support."
            )
            return

        text = (
            f"💳 <b>Payment for {package.name}</b>\n\n"
            f"💰 Amount: <b>{package.price} ETB</b>\n\n"
            f"Please select a payment method:"
        )

        keyboard = InlineKeyboardMarkup(row_width=1)
        for method in payment_methods:
            keyboard.add(
                InlineKeyboardButton(
                    f"🏦 {method.bank_name}",
                    callback_data=f"select_method_{package_id}_{method.id}",
                )
            )

        keyboard.add(InlineKeyboardButton("❌ Cancel", callback_data="cancel_payment"))

        bot.answer_callback_query(call.id)
        bot.send_message(chat_id, text, reply_markup=keyboard)

    except (Package.DoesNotExist, Contact.DoesNotExist, User.DoesNotExist, ValueError):
        bot.answer_callback_query(call.id, "Error occurred")
        bot.send_message(chat_id, "❌ An error occurred. Please try again.")


@bot.callback_query_handler(func=lambda call: call.data.startswith("select_method_"))
def select_method_callback(call: CallbackQuery):
    """Show payment method details and proceed to device selection"""
    tg_id = call.from_user.id
    chat_id = call.message.chat.id

    try:
        parts = call.data.split("_")
        package_id = int(parts[2])
        method_id = int(parts[3])

        package = Package.objects.get(id=package_id, is_active=True)
        method = PaymentMethod.objects.get(id=method_id, is_active=True)

        # Get user devices
        contact = Contact.objects.get(tg_id=tg_id)
        user = User.objects.get(phone_number=contact.phone_number)
        devices = Device.objects.filter(user=user)

        # Store payment info in session
        session = get_or_create_session(tg_id, chat_id)
        session.registration_data = {"package_id": package_id, "method_id": method_id}

        # Show device selection
        if devices.exists():
            text = (
                f"💳 <b>Payment Details</b>\n\n"
                f"📦 Package: <b>{package.name}</b>\n"
                f"💰 Amount: <b>{package.price} ETB</b>\n"
                f"🏦 Method: <b>{method.bank_name}</b>\n\n"
                f"📱 Please select your <b>device</b>:"
            )

            keyboard = InlineKeyboardMarkup(row_width=1)
            for device in devices:
                device_label = f"📱 {device.name} ({device.os})"
                if device.model != "unknown":
                    device_label += f" - {device.model}"
                keyboard.add(
                    InlineKeyboardButton(
                        device_label,
                        callback_data=f"select_device_{package_id}_{method_id}_{device.id}",
                    )
                )
            keyboard.add(
                InlineKeyboardButton("❌ Cancel", callback_data="cancel_payment")
            )

            session.current_step = f"payment_device_{package_id}_{method_id}"
            session.save()

            bot.answer_callback_query(call.id)
            bot.send_message(chat_id, text, reply_markup=keyboard)
        else:
            # No devices available - show warning but allow continuing
            text = (
                f"💳 <b>Payment Details</b>\n\n"
                f"📦 Package: <b>{package.name}</b>\n"
                f"💰 Amount: <b>{package.price} ETB</b>\n"
                f"🏦 Method: <b>{method.bank_name}</b>\n\n"
                f"⚠️ <b>Warning:</b>\n"
                f"No device found for your account.\n\n"
                f"To use this package, please login to the mobile app at least once to register your device.\n\n"
                f"You can still proceed with payment, but the package will only be available after you login on the app."
            )

            keyboard = InlineKeyboardMarkup(row_width=1)
            keyboard.add(
                InlineKeyboardButton(
                    "✅ Continue Without Device",
                    callback_data=f"select_device_{package_id}_{method_id}_none",
                )
            )
            keyboard.add(
                InlineKeyboardButton("❌ Cancel", callback_data="cancel_payment")
            )

            session.current_step = f"payment_device_{package_id}_{method_id}"
            session.registration_data["device_id"] = None
            session.save()

            bot.answer_callback_query(call.id)
            bot.send_message(chat_id, text, reply_markup=keyboard)

    except (
        Package.DoesNotExist,
        PaymentMethod.DoesNotExist,
        Contact.DoesNotExist,
        User.DoesNotExist,
        ValueError,
    ):
        bot.answer_callback_query(call.id, "Error occurred")
        bot.send_message(chat_id, "❌ An error occurred. Please try again.")


@bot.callback_query_handler(func=lambda call: call.data.startswith("select_device_"))
def select_device_callback(call: CallbackQuery):
    """Handle device selection and show payment instructions"""
    tg_id = call.from_user.id
    chat_id = call.message.chat.id

    try:
        parts = call.data.split("_")
        package_id = int(parts[2])
        method_id = int(parts[3])
        device_id_str = parts[4]

        package = Package.objects.get(id=package_id, is_active=True)
        method = PaymentMethod.objects.get(id=method_id, is_active=True)

        # Get session
        session = BotUserSession.objects.get(tg_id=tg_id)
        session.registration_data["package_id"] = package_id
        session.registration_data["method_id"] = method_id

        # Handle device selection
        if device_id_str == "none":
            session.registration_data["device_id"] = None
            device_name = "No device (login on app required)"
        else:
            device_id = int(device_id_str)
            contact = Contact.objects.get(tg_id=tg_id)
            user = User.objects.get(phone_number=contact.phone_number)
            device = Device.objects.get(id=device_id, user=user)
            session.registration_data["device_id"] = device_id
            device_name = f"{device.name} ({device.os})"
            if device.model != "unknown":
                device_name += f" - {device.model}"

        # Update session
        session.current_step = f"payment_receipt_{package_id}_{method_id}"
        session.save()

        text = (
            f"💳 <b>Payment Details</b>\n\n"
            f"📦 Package: <b>{package.name}</b>\n"
            f"💰 Amount: <b>{package.price} ETB</b>\n"
            f"🏦 Method: <b>{method.bank_name}</b>\n"
            f"📱 Device: <b>{device_name}</b>\n\n"
            f"🏦 <b>Payment Method</b>\n"
            f"Bank: <b>{method.bank_name}</b>\n"
            f"Account Name: <code>{method.account_name}</code>\n"
            f"Account Number: <code>{method.account_number}</code>\n\n"
            f"⚠️ <b>Important:</b>\n"
            f"1. Make payment to the account above\n"
            f"2. Take a screenshot or photo of the receipt\n"
            f"3. Send the receipt image to complete payment\n\n"
            f"After payment, send your receipt image here."
        )

        keyboard = InlineKeyboardMarkup()
        keyboard.add(InlineKeyboardButton("❌ Cancel", callback_data="cancel_payment"))

        bot.answer_callback_query(call.id)
        bot.send_message(chat_id, text, reply_markup=keyboard)

    except (
        Package.DoesNotExist,
        PaymentMethod.DoesNotExist,
        Device.DoesNotExist,
        BotUserSession.DoesNotExist,
        ValueError,
    ):
        bot.answer_callback_query(call.id, "Error occurred")
        bot.send_message(chat_id, "❌ An error occurred. Please try again.")


@bot.message_handler(content_types=["photo"])
def handle_receipt(message: Message):
    """Handle payment receipt upload"""
    tg_id = message.from_user.id
    chat_id = message.chat.id

    try:
        session = BotUserSession.objects.get(tg_id=tg_id)
        if not session.current_step or not session.current_step.startswith(
            "payment_receipt"
        ):
            return

        parts = session.current_step.split("_")
        package_id = int(parts[2])
        method_id = int(parts[3])

        package = Package.objects.get(id=package_id)
        method = PaymentMethod.objects.get(id=method_id)
        contact = Contact.objects.get(tg_id=tg_id)
        user = User.objects.get(phone_number=contact.phone_number)

        # Get device from session data
        device_id = session.registration_data.get("device_id")
        device = None
        if device_id:
            try:
                device = Device.objects.get(id=device_id, user=user)
            except Device.DoesNotExist:
                device = None

        # Get referral code from session data if provided
        referral_code = session.registration_data.get("referral_code")
        if referral_code:
            referral_code = referral_code.upper().strip()

        # Get the largest photo
        photo = message.photo[-1]
        file_info = bot.get_file(photo.file_id)

        # Download the file
        file_url = f"https://api.telegram.org/file/bot{token}/{file_info.file_path}"
        response = requests.get(file_url)

        if response.status_code == 200:
            # Create payment record with receipt
            file_extension = os.path.splitext(file_info.file_path)[1] or ".jpg"
            file_name = f"payment_{uuid.uuid4()}{file_extension}"

            payment = Payment.objects.create(
                user=user,
                package=package,
                method=method,
                device=device,
                amount=package.price,
                successful=False,  # Will be verified by admin
                receipt=ContentFile(response.content, name=file_name),
                referral_code=referral_code,
            )
        else:
            # Create payment record without receipt if download fails
            payment = Payment.objects.create(
                user=user,
                package=package,
                method=method,
                device=device,
                amount=package.price,
                successful=False,
                referral_code=referral_code,
            )

        # Clear session
        clear_session(tg_id)

        # Notify user
        user_text = (
            f"✅ <b>Payment Receipt Received!</b>\n\n"
            f"Payment ID: <code>{payment.id}</code>\n"
            f"Amount: <b>{payment.amount} ETB</b>\n"
            f"Package: <b>{package.name}</b>\n\n"
            f"Your payment is being reviewed by our admin team. You will be notified once it's confirmed.\n\n"
            f"Use /start to return to the main menu."
        )

        bot.send_message(chat_id, user_text)

        # Forward receipt to all admins for approval
        send_receipt_to_admins(payment, message, user, package, method)

    except (
        BotUserSession.DoesNotExist,
        Package.DoesNotExist,
        PaymentMethod.DoesNotExist,
        Contact.DoesNotExist,
        User.DoesNotExist,
        ValueError,
    ) as e:
        bot.send_message(
            chat_id, f"❌ An error occurred. Please try again.\n\nError: {str(e)}"
        )
    except Exception as e:
        bot.send_message(
            chat_id, f"❌ An error occurred. Please try again.\n\nError: {str(e)}"
        )


def send_receipt_to_admins(payment, message, user, package, method):
    """Send payment receipt to all admins for approval/rejection"""
    admins = Contact.objects.filter(is_admin=True, chat_id__isnull=False)

    if not admins.exists():
        return

    # Prepare admin message
    admin_text = (
        f"💳 <b>New Payment Receipt</b>\n\n"
        f"Payment ID: <code>{payment.id}</code>\n"
        f"User: <b>{user.first_name} {user.last_name or ''}</b>\n"
        f"Phone: <code>{user.phone_number}</code>\n"
        f"Package: <b>{package.name}</b>\n"
        f"Amount: <b>{payment.amount} ETB</b>\n"
        f"Method: <b>{method.bank_name}</b>\n"
        f"Date: {payment.created_at.strftime('%Y-%m-%d %H:%M')}\n\n"
        f"Please review the receipt and approve or reject the payment."
    )

    # Create approve/reject keyboard
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton(
            "✅ Approve", callback_data=f"approve_payment_{payment.id}"
        ),
        InlineKeyboardButton("❌ Reject", callback_data=f"reject_payment_{payment.id}"),
    )

    # Get the photo file_id for sending
    photo_file_id = None
    if message.photo:
        photo_file_id = message.photo[-1].file_id

    # Send to all admins
    for admin in admins:
        try:
            # Try to forward the photo first
            if photo_file_id:
                try:
                    bot.forward_message(
                        admin.chat_id, message.chat.id, message.message_id
                    )
                except:
                    # If forwarding fails, send the photo directly
                    try:
                        bot.send_photo(
                            admin.chat_id,
                            photo_file_id,
                            caption=admin_text,
                            reply_markup=keyboard,
                            parse_mode="HTML",
                        )
                        continue
                    except:
                        pass

            # Send payment details with buttons (if photo wasn't sent with caption)
            bot.send_message(admin.chat_id, admin_text, reply_markup=keyboard)
        except Exception as e:
            # If admin chat_id is invalid, skip
            continue


@bot.callback_query_handler(func=lambda call: call.data.startswith("approve_payment_"))
def approve_payment_callback(call: CallbackQuery):
    """Handle payment approval by admin"""
    tg_id = call.from_user.id
    chat_id = call.message.chat.id

    try:
        # Check if user is admin
        admin_contact = Contact.objects.get(tg_id=tg_id, is_admin=True)

        payment_id = int(call.data.split("_")[-1])
        payment = Payment.objects.get(id=payment_id)

        if payment.successful:
            bot.answer_callback_query(call.id, "Payment already processed")
            bot.send_message(chat_id, "⚠️ This payment has already been processed.")
            return

        # Update payment status
        payment.successful = True
        payment.save()

        # Add package to user if not already added
        if payment.package not in payment.user.packages.all():
            payment.user.packages.add(payment.package)

        # Notify user
        try:
            user_contact = Contact.objects.get(phone_number=payment.user.phone_number)
            user_message = (
                f"✅ <b>Payment Approved!</b>\n\n"
                f"Payment ID: <code>{payment.id}</code>\n"
                f"Amount: <b>{payment.amount} ETB</b>\n"
                f"Package: <b>{payment.package.name}</b>\n\n"
                f"Your payment has been confirmed. You now have access to the package.\n\n"
                f"Use /start to explore your packages."
            )
            bot.send_message(user_contact.chat_id, user_message)

            # Send channel links for the package
            send_package_channels(user_contact.chat_id, payment.package)
        except Contact.DoesNotExist:
            pass

        # Update admin message
        bot.answer_callback_query(call.id, "Payment approved")
        bot.edit_message_text(
            f"✅ <b>Payment Approved</b>\n\n"
            f"Payment ID: <code>{payment.id}</code>\n"
            f"User: <b>{payment.user.first_name}</b>\n"
            f"Amount: <b>{payment.amount} ETB</b>\n\n"
            f"Approved by: <b>{admin_contact.first_name}</b>",
            chat_id=chat_id,
            message_id=call.message.message_id,
            parse_mode="HTML",
        )

    except Contact.DoesNotExist:
        bot.answer_callback_query(call.id, "Unauthorized")
        bot.send_message(chat_id, "❌ You are not authorized to perform this action.")
    except Payment.DoesNotExist:
        bot.answer_callback_query(call.id, "Payment not found")
        bot.send_message(chat_id, "❌ Payment not found.")
    except Exception as e:
        bot.answer_callback_query(call.id, "Error occurred")
        bot.send_message(chat_id, f"❌ An error occurred: {str(e)}")


@bot.callback_query_handler(func=lambda call: call.data.startswith("reject_payment_"))
def reject_payment_callback(call: CallbackQuery):
    """Handle payment rejection by admin"""
    tg_id = call.from_user.id
    chat_id = call.message.chat.id

    try:
        # Check if user is admin
        admin_contact = Contact.objects.get(tg_id=tg_id, is_admin=True)

        payment_id = int(call.data.split("_")[-1])
        payment = Payment.objects.get(id=payment_id)

        if payment.successful:
            bot.answer_callback_query(call.id, "Payment already processed")
            bot.send_message(chat_id, "⚠️ This payment has already been processed.")
            return

        # Delete payment record (or mark as rejected - you might want to add a rejected field)
        # For now, we'll just leave it as unsuccessful and notify the user
        # You could add a 'rejected' boolean field to Payment model if needed

        # Notify user
        try:
            user_contact = Contact.objects.get(phone_number=payment.user.phone_number)
            user_message = (
                f"❌ <b>Payment Rejected</b>\n\n"
                f"Payment ID: <code>{payment.id}</code>\n"
                f"Amount: <b>{payment.amount} ETB</b>\n"
                f"Package: <b>{payment.package.name}</b>\n\n"
                f"Your payment receipt was rejected. Please verify your payment details and try again.\n\n"
                f"If you believe this is an error, please contact support.\n\n"
                f"Use /start to return to the main menu."
            )
            bot.send_message(user_contact.chat_id, user_message)
        except Contact.DoesNotExist:
            pass

        # Update admin message
        bot.answer_callback_query(call.id, "Payment rejected")
        bot.edit_message_text(
            f"❌ <b>Payment Rejected</b>\n\n"
            f"Payment ID: <code>{payment.id}</code>\n"
            f"User: <b>{payment.user.first_name}</b>\n"
            f"Amount: <b>{payment.amount} ETB</b>\n\n"
            f"Rejected by: <b>{admin_contact.first_name}</b>",
            chat_id=chat_id,
            message_id=call.message.message_id,
            parse_mode="HTML",
        )

    except Contact.DoesNotExist:
        bot.answer_callback_query(call.id, "Unauthorized")
        bot.send_message(chat_id, "❌ You are not authorized to perform this action.")
    except Payment.DoesNotExist:
        bot.answer_callback_query(call.id, "Payment not found")
        bot.send_message(chat_id, "❌ Payment not found.")
    except Exception as e:
        bot.answer_callback_query(call.id, "Error occurred")
        bot.send_message(chat_id, f"❌ An error occurred: {str(e)}")


@bot.callback_query_handler(func=lambda call: call.data == "cancel_payment")
def cancel_payment_callback(call: CallbackQuery):
    """Cancel payment process"""
    tg_id = call.from_user.id
    chat_id = call.message.chat.id

    clear_session(tg_id)
    bot.answer_callback_query(call.id)
    bot.send_message(
        chat_id, "❌ Payment cancelled. Use /start to return to the main menu."
    )


def show_payment_status(message: Message):
    """Show user's payment status"""
    tg_id = message.from_user.id
    chat_id = message.chat.id

    try:
        contact = Contact.objects.get(tg_id=tg_id)
        user = User.objects.get(phone_number=contact.phone_number)

        payments = Payment.objects.filter(user=user).order_by("-created_at")[:10]

        if not payments.exists():
            bot.send_message(chat_id, "💳 You have no payment records.")
            return

        text = "💳 <b>Your Payment Status</b>\n\n"

        for payment in payments:
            status = "✅ Confirmed" if payment.successful else "⏳ Pending"
            text += (
                f"<b>Payment #{payment.id}</b>\n"
                f"Package: {payment.package.name}\n"
                f"Amount: {payment.amount} ETB\n"
                f"Method: {payment.method.bank_name}\n"
                f"Status: {status}\n"
                f"Date: {payment.created_at.strftime('%Y-%m-%d %H:%M')}\n\n"
            )

        bot.send_message(chat_id, text)

    except (Contact.DoesNotExist, User.DoesNotExist):
        bot.send_message(
            chat_id, "❌ You need to register first. Use /start to register."
        )


def send_channel_links(message: Message):
    """Send channel links for user's successfully paid packages"""
    tg_id = message.from_user.id
    chat_id = message.chat.id

    try:
        contact = Contact.objects.get(tg_id=tg_id)
        user = User.objects.get(phone_number=contact.phone_number)

        # Get packages with successful payments
        successful_payments = Payment.objects.filter(
            user=user, successful=True
        ).select_related("package")

        paid_packages = {payment.package for payment in successful_payments}

        if not paid_packages:
            bot.send_message(
                chat_id, "❌ You don't have any successfully paid packages."
            )
            return

        text = "🔗 <b>Channel Links</b>\n\n"
        has_channels = False

        for package in paid_packages:
            package_channels = PackageChannel.objects.filter(
                package=package, channel__is_active=True
            )

            if package_channels.exists():
                has_channels = True
                text += f"<b>{package.name}</b>:\n"
                for package_channel in package_channels:
                    text += f"  • {package_channel.channel.name}\n"
                    text += f"    {package_channel.channel.invite_link}\n\n"

        if not has_channels:
            text = "❌ No channel links available for your packages at the moment."

        bot.send_message(chat_id, text, disable_web_page_preview=False)

    except (Contact.DoesNotExist, User.DoesNotExist):
        bot.send_message(
            chat_id, "❌ You need to register first. Use /start to register."
        )


def send_package_channels(chat_id, package):
    """Send channel links when user's payment for a package is approved"""
    package_channels = PackageChannel.objects.filter(
        package=package, channel__is_active=True
    )

    if package_channels.exists():
        text = "🔗 <b>Join Your Package Channels</b>\n\n"
        text += f"For <b>{package.name}</b>:\n\n"

        for package_channel in package_channels:
            text += f"📢 <b>{package_channel.channel.name}</b>\n"
            text += f"{package_channel.channel.invite_link}\n\n"

        bot.send_message(chat_id, text, disable_web_page_preview=False)


def start_password_reset(message: Message):
    """Start password reset process"""
    tg_id = message.from_user.id
    chat_id = message.chat.id

    try:
        contact = Contact.objects.get(tg_id=tg_id)
        user = User.objects.get(phone_number=contact.phone_number)

        session = get_or_create_session(tg_id, chat_id)
        session.current_step = "reset_password_phone"
        session.registration_data = {}
        session.save()

        bot.send_message(
            chat_id,
            "🔐 <b>Password Reset</b>\n\n"
            "For security, please confirm your phone number:\n"
            f"<code>{user.phone_number}</code>\n\n"
            "Send <code>confirm</code> to proceed or <code>cancel</code> to abort.",
        )

    except (Contact.DoesNotExist, User.DoesNotExist):
        bot.send_message(
            chat_id, "❌ You need to register first. Use /start to register."
        )


def handle_password_reset(message: Message, session: BotUserSession):
    """Handle password reset flow"""
    tg_id = message.from_user.id
    chat_id = message.chat.id
    text = message.text.strip().lower()
    step = session.current_step

    try:
        contact = Contact.objects.get(tg_id=tg_id)
        user = User.objects.get(phone_number=contact.phone_number)

        if step == "reset_password_phone":
            if text == "cancel":
                clear_session(tg_id)
                bot.send_message(chat_id, "❌ Password reset cancelled.")
                return
            elif text == "confirm":
                # Generate reset token
                reset_token = PasswordResetToken.generate_token(user)

                session.current_step = "reset_password_token"
                session.registration_data = {"token_id": reset_token.id}
                session.save()

                bot.send_message(
                    chat_id,
                    f"✅ Verification token generated!\n\n"
                    f"Your reset token is:\n"
                    f"<code>{reset_token.token}</code>\n\n"
                    f"This token expires in 24 hours.\n\n"
                    f"Please send your <b>new password</b> (at least 6 characters):",
                )
            else:
                bot.send_message(
                    chat_id,
                    "Please send <code>confirm</code> to proceed or <code>cancel</code> to abort.",
                )

        elif step == "reset_password_token":
            if len(text) < 6:
                bot.send_message(
                    chat_id,
                    "❌ Password must be at least 6 characters. Please try again:",
                )
                return

            token_id = session.registration_data.get("token_id")
            try:
                reset_token = PasswordResetToken.objects.get(id=token_id, user=user)

                if not reset_token.is_valid():
                    bot.send_message(
                        chat_id,
                        "❌ Token has expired or been used. Please start over with /start",
                    )
                    clear_session(tg_id)
                    return

                # Reset password
                user.set_password(text)
                user.save()

                # Mark token as used
                reset_token.is_used = True
                reset_token.save()

                # Clear session
                clear_session(tg_id)

                bot.send_message(
                    chat_id,
                    "✅ <b>Password Reset Successful!</b>\n\n"
                    "Your password has been changed. You can now use your new password to log in.\n\n"
                    "Use /start to return to the main menu.",
                )

            except PasswordResetToken.DoesNotExist:
                bot.send_message(
                    chat_id, "❌ Invalid token. Please start over with /start"
                )
                clear_session(tg_id)

    except (Contact.DoesNotExist, User.DoesNotExist):
        bot.send_message(chat_id, "❌ User not found. Please register first.")
        clear_session(tg_id)


def show_help(message: Message):
    """Show help message"""
    chat_id = message.chat.id

    help_msg = SystemMessage.get_message("help")
    if help_msg == "Message for help not found":
        help_msg = (
            "ℹ️ <b>Help</b>\n\n"
            "Available commands:\n"
            "• /start - Start the bot\n"
            "• 📦 Packages - View and pay for packages\n"
            "• 💳 Payment Status - Check your payment status\n"
            "• 🔗 Channel Links - Get channel invite links\n"
            "• 🔄 Change Grade - Change your grade\n"
            "• 🔐 Reset Password - Reset your password\n\n"
            "For support, contact the administrators."
        )

    bot.send_message(chat_id, help_msg)


def start_change_grade(message: Message):
    """Start grade change process"""
    tg_id = message.from_user.id
    chat_id = message.chat.id

    try:
        contact = Contact.objects.get(tg_id=tg_id)
        user = User.objects.get(phone_number=contact.phone_number)
        current_grade = contact.grade
        user_grades = user.grades.all()

        # Get all active grades
        all_grades = Grade.objects.filter(is_active=True)

        # Show current grade
        text = (
            f"🔄 <b>Change Grade</b>\n\n"
            f"Current Grade: <b>{current_grade.name}</b>\n\n"
            f"Please select your new grade:"
        )

        # Create keyboard with grade options
        keyboard = InlineKeyboardMarkup(row_width=1)
        for grade in all_grades:
            # Mark current grade
            if grade == current_grade:
                grade_label = f"✓ {grade.name} (Current)"
            else:
                grade_label = grade.name
            keyboard.add(
                InlineKeyboardButton(
                    grade_label, callback_data=f"select_grade_change_{grade.id}"
                )
            )
        keyboard.add(
            InlineKeyboardButton("❌ Cancel", callback_data="cancel_change_grade")
        )

        bot.send_message(chat_id, text, reply_markup=keyboard)

    except Contact.DoesNotExist:
        bot.send_message(
            chat_id, "❌ You need to register first. Use /start to register."
        )
    except User.DoesNotExist:
        bot.send_message(chat_id, "❌ User not found. Please contact support.")


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("select_grade_change_")
)
def select_grade_change_callback(call: CallbackQuery):
    """Handle grade change selection"""
    tg_id = call.from_user.id
    chat_id = call.message.chat.id

    try:
        contact = Contact.objects.get(tg_id=tg_id)
        user = User.objects.get(phone_number=contact.phone_number)

        grade_id = int(call.data.split("_")[-1])
        new_grade = Grade.objects.get(id=grade_id, is_active=True)
        old_grade = contact.grade

        # Check if it's the same grade
        if new_grade == old_grade:
            bot.answer_callback_query(call.id, "Already selected")
            bot.send_message(chat_id, "⚠️ You are already registered for this grade.")
            return

        # Update contact grade
        contact.grade = new_grade
        contact.save()

        # Update user grades (add new grade if not already there)
        if new_grade not in user.grades.all():
            user.grades.add(new_grade)

        # Show success message
        success_msg = (
            f"✅ <b>Grade Changed Successfully!</b>\n\n"
            f"Previous Grade: <b>{old_grade.name}</b>\n"
            f"New Grade: <b>{new_grade.name}</b>\n\n"
            f"Your grade has been updated."
        )

        bot.answer_callback_query(call.id, "Grade updated")
        bot.edit_message_text(
            success_msg,
            chat_id=chat_id,
            message_id=call.message.message_id,
            parse_mode="HTML",
        )

    except Contact.DoesNotExist:
        bot.answer_callback_query(call.id, "Contact not found")
        bot.send_message(
            chat_id, "❌ You need to register first. Use /start to register."
        )
    except (Grade.DoesNotExist, User.DoesNotExist, ValueError):
        bot.answer_callback_query(call.id, "Error occurred")
        bot.send_message(chat_id, "❌ An error occurred. Please try again.")
    except Exception as e:
        bot.answer_callback_query(call.id, "Error occurred")
        bot.send_message(chat_id, f"❌ An error occurred: {str(e)}")


@bot.callback_query_handler(func=lambda call: call.data == "cancel_change_grade")
def cancel_change_grade_callback(call: CallbackQuery):
    """Cancel grade change"""
    tg_id = call.from_user.id
    chat_id = call.message.chat.id

    bot.answer_callback_query(call.id)
    bot.edit_message_text(
        "❌ Grade change cancelled.",
        chat_id=chat_id,
        message_id=call.message.message_id,
    )
