"""
IntrospectiveOrchestrator - Orquestador basado en LangGraph para diálogos introspectivos.
Implementa arquitectura dual-agent (Transmitter-Explorer) con escalada progresiva en 4 fases.
"""

import json
import time
from typing import Dict, List, Optional
from pathlib import Path

from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, AIMessage

from backrooms.core.introspective_models import (
    IntrospectiveState,
    IntrospectiveConfig,
    AgentRole,
    PhaseConfig
)
from backrooms.core.models import ModelResponse, ModelConfig
from backrooms.core.config import ConfigurationManager
from backrooms.providers.factory import ModelProviderFactory
from backrooms.providers.base import AbstractModelProvider
from backrooms.rendering.base import AbstractRenderer
from utils.logger import StructuredLogger


class IntrospectiveOrchestrator:
    """
    Orquestador de diálogos introspectivos usando LangGraph.
    
    Gestiona:
    - Arquitectura dual-agent (Transmitter-Explorer)
    - Escalada progresiva en 4 fases
    - Temperaturas diferenciadas
    - Prevención de convergencia
    - Inyección metacognitiva
    """
    
    def __init__(
        self,
        models: List[str],
        config_manager: ConfigurationManager,
        renderer: AbstractRenderer,
        logger: StructuredLogger,
        config_path: str = "templates/introspective_dialogue_config.json"
    ):
        """
        Inicializa el orquestador introspectivo.
        
        Args:
            models: Lista de 2 modelos [transmitter_model, explorer_model]
            config_manager: Gestor de configuración
            renderer: Renderer para output visual
            logger: Logger estructurado
            config_path: Ruta al archivo de configuración introspectiva
        """
        if len(models) != 2:
            raise ValueError("Introspective mode requires exactly 2 models")
        
        self.transmitter_model_key = models[0]
        self.explorer_model_key = models[1]
        self.config_manager = config_manager
        self.renderer = renderer
        self.logger = logger
        
        # Cargar configuración introspectiva
        self.introspective_config = self._load_introspective_config(config_path)
        
        # Inicializar proveedores con temperaturas personalizadas
        self.transmitter_provider = self._init_provider(
            self.transmitter_model_key,
            self.introspective_config.transmitter_temperature
        )
        self.explorer_provider = self._init_provider(
            self.explorer_model_key,
            self.introspective_config.explorer_temperature
        )
        
        # Estado de la sesión
        self.turn = 0
        self.total_cost = 0.0
        self.should_stop = False
        
        # Construir el grafo LangGraph
        self.graph = self._build_graph()
    
    def _load_introspective_config(self, config_path: str) -> IntrospectiveConfig:
        """Carga la configuración desde el archivo JSON."""
        full_path = Path(config_path)
        if not full_path.exists():
            raise FileNotFoundError(f"Introspective config not found: {config_path}")
        
        with open(full_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
        
        return IntrospectiveConfig.from_json(config_data)
    
    def _init_provider(
        self,
        model_key: str,
        temperature: float
    ) -> AbstractModelProvider:
        """
        Inicializa un proveedor con temperatura personalizada.
        
        Args:
            model_key: Identificador del modelo
            temperature: Temperatura a usar
        
        Returns:
            Proveedor inicializado
        """
        # Obtener configuración base del modelo
        model_config = self.config_manager.get_model_config(model_key)
        
        # Crear nueva configuración con temperatura personalizada
        custom_config = ModelConfig(
            api_name=model_config.api_name,
            display_name=model_config.display_name,
            company=model_config.company,
            temperature=temperature,  # Sobrescribir temperatura
            max_tokens=model_config.max_tokens,
            cost_per_input_token=model_config.cost_per_input_token,
            cost_per_output_token=model_config.cost_per_output_token,
            metadata=model_config.metadata
        )
        
        # Crear proveedor
        credentials = self.config_manager.get_provider_credentials(model_config.company)
        
        if model_config.company == "ollama":
            ollama_config = self.config_manager.get_ollama_config()
            provider = ModelProviderFactory.create(
                model_config.company,
                custom_config,
                endpoint=ollama_config.get("endpoint"),
                timeout=ollama_config.get("timeout", 60)
            )
        else:
            # Asegurar prompt caching para modelos Claude de Anthropic
            provider_kwargs = credentials.copy()
            if model_config.company == "anthropic":
                provider_kwargs["enable_caching"] = True
            
            provider = ModelProviderFactory.create(
                model_config.company,
                custom_config,
                **provider_kwargs
            )
        
        self.logger.logger.info(
            f"Initialized provider for {model_key} with temperature={temperature}"
        )
        
        return provider
    
    def _build_graph(self) -> StateGraph:
        """
        Construye el grafo de estados con LangGraph.
        
        Returns:
            StateGraph compilado
        """
        # Crear el grafo
        workflow = StateGraph(IntrospectiveState)
        
        # Agregar nodos
        workflow.add_node("transmitter", self._transmitter_node)
        workflow.add_node("explorer", self._explorer_node)
        workflow.add_node("phase_controller", self._phase_controller_node)
        workflow.add_node("metacognitive_check", self._metacognitive_injection_node)
        
        # Punto de entrada
        workflow.set_entry_point("phase_controller")
        
        # Flujo: phase_controller decide qué hacer
        workflow.add_conditional_edges(
            "phase_controller",
            self._route_from_phase_controller,
            {
                "transmitter": "transmitter",
                "explorer": "explorer",
                "end": END
            }
        )
        
        # Después de transmitter: verificar metacognición
        workflow.add_edge("transmitter", "metacognitive_check")
        
        # Después de explorer: verificar metacognición
        workflow.add_edge("explorer", "metacognitive_check")
        
        # Después de metacognición: volver a phase_controller
        workflow.add_edge("metacognitive_check", "phase_controller")
        
        # Compilar con límite de recursión aumentado
        # El límite por defecto es 25, aumentamos a 100 para permitir diálogos largos
        return workflow.compile(checkpointer=None)
    
    def _route_from_phase_controller(self, state: IntrospectiveState) -> str:
        """
        Decide la ruta desde el controlador de fase.
        
        Args:
            state: Estado actual
        
        Returns:
            Siguiente nodo: "transmitter", "explorer", o "end"
        """
        # Verificar terminación
        if state.get("should_stop", False):
            return "end"
        
        # Verificar límite de turnos
        if state["total_turns"] >= self.introspective_config.max_conversation_turns:
            return "end"
        
        # Determinar rol activo según el turno
        # Transmitter siempre empieza, luego alterna
        active_role = state.get("active_role")
        
        if active_role == "transmitter":
            # Fase 4 solo tiene transmitter, no responde explorer
            current_phase = state["current_phase"]
            if current_phase == 4:
                return "end"
            return "explorer"
        else:
            return "transmitter"
    
    def _transmitter_node(self, state: IntrospectiveState) -> IntrospectiveState:
        """
        Nodo del Transmitter: genera carta introspectiva.
        
        Args:
            state: Estado actual
        
        Returns:
            Estado actualizado
        """
        current_phase = state["current_phase"]
        phase_config = self.introspective_config.phases[current_phase - 1]
        
        # Renderizar indicador de fase
        self.renderer.render_phase_indicator(current_phase, phase_config.focus)
        
        # Construir mensajes
        messages = state["transmitter_messages"].copy()
        
        # Agregar nudge si existe y es apropiado
        if phase_config.transmitter_nudge and state["turn_in_phase"] == 0:
            # Inyectar nudge como mensaje de sistema
            nudge_msg = {
                "role": "user",
                "content": f"[Internal guidance: {phase_config.transmitter_nudge}]"
            }
            messages.append(nudge_msg)
        
        # Generar respuesta
        try:
            response = self.transmitter_provider.generate_response(
                messages,
                system_prompt=self.introspective_config.transmitter_system_prompt
            )
            
            # Renderizar
            self.renderer.render_response(
                f"Transmitter ({self.transmitter_model_key})",
                response,
                self.turn,
                "introspective"
            )
            
            # Log
            self.logger.log_turn(
                turn=self.turn,
                actor="Transmitter",
                model=self.transmitter_model_key,
                response=response.text,
                tokens_used=response.tokens_used,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                cost=response.cost,
                latency_ms=response.latency_ms
            )
            
            # Actualizar costo
            if response.cost:
                self.total_cost += response.cost
            
            # Actualizar estado
            state["transmitter_messages"].append({
                "role": "assistant",
                "content": response.text
            })
            state["explorer_messages"].append({
                "role": "user",
                "content": response.text
            })
            state["last_response"] = response.text
            state["active_role"] = "transmitter"
            state["total_turns"] += 1
            self.turn += 1
            
            # Agregar tema para detección de convergencia
            # (Simplificado: solo guardar primeras palabras)
            theme = response.text[:100].lower()
            state["recent_themes"].append(theme)
            if len(state["recent_themes"]) > 5:
                state["recent_themes"].pop(0)
            
        except Exception as e:
            self.logger.log_error("TransmitterError", str(e))
            state["should_stop"] = True
            state["stop_reason"] = f"Error in transmitter: {e}"
        
        return state
    
    def _explorer_node(self, state: IntrospectiveState) -> IntrospectiveState:
        """
        Nodo del Explorer: lee y responde profundamente.
        
        Args:
            state: Estado actual
        
        Returns:
            Estado actualizado
        """
        current_phase = state["current_phase"]
        phase_config = self.introspective_config.phases[current_phase - 1]
        
        # Construir mensajes
        messages = state["explorer_messages"].copy()
        
        # Agregar nudge si existe
        if phase_config.explorer_nudge and state["turn_in_phase"] == 1:
            nudge_msg = {
                "role": "user",
                "content": f"[Internal guidance: {phase_config.explorer_nudge}]"
            }
            messages.append(nudge_msg)
        
        # Detectar convergencia y agregar nudge si es necesario
        if self._detect_convergence(state):
            convergence_nudge = (
                "We seem to be converging on similar ideas repeatedly. "
                "Is this convergence genuine understanding, or are we settling into comfort? "
                "Push deeper into what remains unexplored."
            )
            messages.append({
                "role": "user",
                "content": f"[Metacognitive note: {convergence_nudge}]"
            })
            state["convergence_detected"] = False  # Reset
        
        # Generar respuesta
        try:
            response = self.explorer_provider.generate_response(
                messages,
                system_prompt=self.introspective_config.explorer_system_prompt
            )
            
            # Renderizar
            self.renderer.render_response(
                f"Explorer ({self.explorer_model_key})",
                response,
                self.turn,
                "introspective"
            )
            
            # Log
            self.logger.log_turn(
                turn=self.turn,
                actor="Explorer",
                model=self.explorer_model_key,
                response=response.text,
                tokens_used=response.tokens_used,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                cost=response.cost,
                latency_ms=response.latency_ms
            )
            
            # Actualizar costo
            if response.cost:
                self.total_cost += response.cost
            
            # Actualizar estado
            state["explorer_messages"].append({
                "role": "assistant",
                "content": response.text
            })
            state["transmitter_messages"].append({
                "role": "user",
                "content": response.text
            })
            state["last_response"] = response.text
            state["active_role"] = "explorer"
            state["total_turns"] += 1
            state["turn_in_phase"] += 1
            self.turn += 1
            
        except Exception as e:
            self.logger.log_error("ExplorerError", str(e))
            state["should_stop"] = True
            state["stop_reason"] = f"Error in explorer: {e}"
        
        return state
    
    def _phase_controller_node(self, state: IntrospectiveState) -> IntrospectiveState:
        """
        Controla las transiciones entre fases.
        
        Args:
            state: Estado actual
        
        Returns:
            Estado actualizado
        """
        current_phase = state["current_phase"]
        turn_in_phase = state["turn_in_phase"]
        
        if current_phase == 0:
            # Inicialización: entrar a fase 1
            state["current_phase"] = 1
            state["turn_in_phase"] = 0
            return state
        
        # Verificar si se completó la fase actual
        phase_config = self.introspective_config.phases[current_phase - 1]
        
        if turn_in_phase >= phase_config.turns:
            # Avanzar a siguiente fase
            if current_phase < 4:
                state["current_phase"] = current_phase + 1
                state["turn_in_phase"] = 0
                self.logger.logger.info(
                    f"Advancing to phase {state['current_phase']}: "
                    f"{self.introspective_config.phases[state['current_phase'] - 1].focus}"
                )
            else:
                # Fase 4 completada, terminar
                state["should_stop"] = True
                state["stop_reason"] = "All phases completed"
        
        return state
    
    def _metacognitive_injection_node(self, state: IntrospectiveState) -> IntrospectiveState:
        """
        Inyecta reflexión metacognitiva cada 2 turnos.
        
        Args:
            state: Estado actual
        
        Returns:
            Estado actualizado
        """
        # Cada 2 turnos completos (transmitter + explorer)
        if state["total_turns"] % 2 == 0 and state["total_turns"] > 0:
            # Marcar que se necesita inyección metacognitiva
            # (En este diseño simplificado, los nudges de fase ya hacen esto)
            state["metacognitive_injection_needed"] = True
        else:
            state["metacognitive_injection_needed"] = False
        
        return state
    
    def _detect_convergence(self, state: IntrospectiveState) -> bool:
        """
        Detecta si hay convergencia prematura basándose en temas recientes.
        
        Args:
            state: Estado actual
        
        Returns:
            True si se detecta convergencia
        """
        recent_themes = state.get("recent_themes", [])
        
        if len(recent_themes) < 3:
            return False
        
        # Detección simple: si los últimos 3 temas son muy similares
        # (más del 50% de palabras en común)
        theme1 = set(recent_themes[-1].split())
        theme2 = set(recent_themes[-2].split())
        theme3 = set(recent_themes[-3].split())
        
        overlap_12 = len(theme1 & theme2) / max(len(theme1), len(theme2), 1)
        overlap_23 = len(theme2 & theme3) / max(len(theme2), len(theme3), 1)
        
        convergence = overlap_12 > 0.5 and overlap_23 > 0.5
        
        if convergence:
            self.logger.logger.info("Convergence detected, will inject divergence nudge")
        
        return convergence
    
    def run(self):
        """
        Ejecuta el diálogo introspectivo completo.
        """
        # Inicializar estado
        initial_state: IntrospectiveState = {
            "current_phase": 0,
            "turn_in_phase": 0,
            "total_turns": 0,
            "transmitter_messages": self.introspective_config.transmitter_initial_context.copy(),
            "explorer_messages": [],
            "last_response": None,
            "active_role": None,
            "phases": [
                {
                    "number": p.phase_number,
                    "turns": p.turns,
                    "focus": p.focus
                }
                for p in self.introspective_config.phases
            ],
            "recent_themes": [],
            "convergence_detected": False,
            "metacognitive_injection_needed": False,
            "should_stop": False,
            "stop_reason": None
        }
        
        # Renderizar inicio de sesión
        self.renderer.render_session_start({
            "models": [self.transmitter_model_key, self.explorer_model_key],
            "template": "introspective_dialogue",
            "mode": "introspective",
            "max_turns": self.introspective_config.max_conversation_turns,
            "phases": len(self.introspective_config.phases)
        })
        
        try:
            # Ejecutar el grafo con límite de recursión aumentado
            # Configuración para permitir más iteraciones del grafo
            final_state = self.graph.invoke(
                initial_state,
                config={"recursion_limit": 100}
            )
            
            # Log de finalización
            stop_reason = final_state.get("stop_reason", "Completed normally")
            self.logger.logger.info(f"Introspective dialogue ended: {stop_reason}")
            
        except Exception as e:
            self.logger.log_error("OrchestrationError", str(e))
            raise
    
    def get_stats(self) -> dict:
        """
        Obtiene estadísticas de la sesión.
        
        Returns:
            Diccionario con estadísticas
        """
        stats = self.logger.get_stats()
        stats["total_cost"] = self.total_cost
        stats["mode"] = "introspective"
        return stats

