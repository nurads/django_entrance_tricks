from decimal import Decimal

from django.conf import settings
from django.shortcuts import render
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from .models import Agent, AgentRedemption, Device
from .serializers import (
    AgentApplicationSerializer,
    AgentRedemptionSerializer,
    AgentStatusSerializer,
    DeviceSerializer,
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
)


# Create your views here.
class AuthViewset(viewsets.GenericViewSet):

    @action(
        detail=False,
        methods=["post"],
        url_path="login",
        serializer_class=LoginSerializer,
    )
    def login(
        self,
        request,
    ):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["post"],
        url_path="register",
        serializer_class=RegisterSerializer,
    )
    def register(
        self,
        request,
    ):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(
        detail=False,
        methods=["get"],
        url_path="me",
        permission_classes=[IsAuthenticated],
        serializer_class=UserSerializer,  # Assuming you have a UserSerializer defined
    )
    def me(
        self,
        request,
    ):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["patch"],
        url_path="me/update",
        serializer_class=UserSerializer,
        permission_classes=[IsAuthenticated],
    )
    def update_profile(self, request, *args, **kwargs):
        serializer = self.get_serializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["delete"],
        url_path="me/delete-account",
        permission_classes=[IsAuthenticated],
    )
    def delete_account(self, request, *args, **kwargs):
        request.user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class DeviceViewset(viewsets.mixins.CreateModelMixin, viewsets.GenericViewSet):
    serializer_class = DeviceSerializer
    queryset = Device.objects.all()
    permission_classes = [IsAuthenticated]


class AgentViewset(viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]

    @action(
        detail=False,
        methods=["post"],
        url_path="apply",
        serializer_class=AgentApplicationSerializer,
    )
    def apply(self, request):
        """Apply to be an agent"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        agent = serializer.save()
        return Response(
            AgentStatusSerializer(agent).data, status=status.HTTP_201_CREATED
        )

    @action(
        detail=False,
        methods=["get"],
        url_path="status",
        serializer_class=AgentStatusSerializer,
    )
    def status(self, request):
        """View agent status"""
        try:
            agent = Agent.objects.get(user=request.user)
            serializer = self.get_serializer(agent)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Agent.DoesNotExist:
            return Response(
                {"detail": "You have not applied to be an agent."},
                status=status.HTTP_404_NOT_FOUND,
            )


class AgentRedemptionViewset(viewsets.GenericViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = AgentRedemptionSerializer
    queryset = AgentRedemption.objects.all().select_related(
        "agent", "agent__user", "processed_by"
    )

    @action(
        detail=False,
        methods=["post"],
        url_path="redeem",
    )
    def redeem(self, request):
        """Endpoint for agents to redeem all their coins"""
        notes = request.data.get("notes", "")

        try:
            agent = Agent.objects.get(user=request.user, is_approved=True)
        except Agent.DoesNotExist:
            return Response(
                {"detail": "Agent not found or not approved."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if agent.coins <= 0:
            return Response(
                {"detail": "No coins available to redeem."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check minimum redemption coins requirement
        min_redeem_coins = getattr(settings, "MIN_REDEEM_COINS", 100)
        if agent.coins < min_redeem_coins:
            return Response(
                {
                    "detail": f"Minimum {min_redeem_coins} coins required to redeem. You have {agent.coins} coins."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Redeem all available coins
        coins_redeemed = agent.coins

        # Calculate birr_amount using COIN_TO_BIRR_RATE (value of 1 coin in birr)
        coin_to_birr_rate = getattr(settings, "COIN_TO_BIRR_RATE", 25)
        birr_amount = Decimal(coins_redeemed) * Decimal(coin_to_birr_rate)

        # Create redemption
        redemption = AgentRedemption.objects.create(
            agent=agent,
            coins_redeemed=coins_redeemed,
            birr_amount=birr_amount,
            notes=notes,
            processed_by=request.user,
            status="pending",
        )

        # Deduct all coins from agent
        agent.coins = 0
        agent.save()

        serializer = self.get_serializer(redemption)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(
        detail=True,
        methods=["patch"],
        url_path="approve",
        permission_classes=[IsAdminUser],
    )
    def approve(self, request, pk=None):
        """Approve a redemption"""
        try:
            redemption = AgentRedemption.objects.get(pk=pk)
        except AgentRedemption.DoesNotExist:
            return Response(
                {"detail": "Redemption not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if redemption.status != "pending":
            return Response(
                {"detail": f"Redemption is already {redemption.status}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Add birr_amount to agent earnings
        agent = redemption.agent
        agent.earnings += redemption.birr_amount
        agent.save()

        redemption.status = "approved"
        redemption.processed_by = request.user
        redemption.processed_at = timezone.now()
        redemption.save()

        serializer = self.get_serializer(redemption)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=True,
        methods=["patch"],
        url_path="reject",
        permission_classes=[IsAdminUser],
    )
    def reject(self, request, pk=None):
        """Reject a redemption and return coins to agent"""
        try:
            redemption = AgentRedemption.objects.get(pk=pk)
        except AgentRedemption.DoesNotExist:
            return Response(
                {"detail": "Redemption not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if redemption.status != "pending":
            return Response(
                {"detail": f"Redemption is already {redemption.status}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Return coins to agent
        redemption.agent.coins += redemption.coins_redeemed
        redemption.agent.save()

        redemption.status = "rejected"
        redemption.processed_by = request.user
        redemption.processed_at = timezone.now()
        redemption.notes = request.data.get("notes", redemption.notes)
        redemption.save()

        serializer = self.get_serializer(redemption)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["get"],
        url_path="list",
        permission_classes=[IsAdminUser],
    )
    def list_redemptions(self, request):
        """List all redemptions"""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
