"""
Módulo de Análisis Multidimensional para Conversaciones Introspectivas
======================================================================
Analiza diálogos introspectivos entre agentes LLM para extraer insights emergentes,
detectar modos de fallo y medir profundidad introspectiva.

Basado en investigación sobre:
- Habilidades emergentes en LLMs (Wei et al., 2022)
- Prompting metacognitivo (Wang et al., 2023)
- Sistemas de diálogo multi-agente (Wu et al., 2023)
"""

import json
import re
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass, asdict
from collections import Counter
from pathlib import Path
import logging

from backrooms.providers.factory import ModelProviderFactory
from backrooms.providers.base import AbstractModelProvider
from backrooms.core.config import ConfigurationManager
from backrooms.core.models import ModelConfig


@dataclass
class ConversationTurn:
    """Turno individual en la conversación"""
    turn_number: int
    agent_role: str  # 'transmitter' o 'explorer'
    content: str
    word_count: int
    tokens_used: Optional[int] = None
    cost: Optional[float] = None


@dataclass
class AnalysisResult:
    """Resultado completo del análisis"""
    # Métricas estructurales
    convergence_score: float  # 0-1, mayor = más convergencia
    role_adherence_score: float  # 0-1, mayor = mejor adherencia a roles
    escalation_trajectory: List[float]  # Score de profundidad por turno
    repetition_metrics: Dict[str, Any]
    
    # Análisis de contenido
    emergent_concepts: List[Dict[str, Any]]
    thematic_evolution: Dict[str, Any]
    genuine_vs_performative: Dict[str, Any]
    
    # Detección de fallos
    failure_modes: List[Dict[str, Any]]
    stagnation_points: List[int]
    
    # Insights profundos
    introspective_depth_map: Dict[int, float]
    novel_framings: List[str]
    unresolved_tensions: List[str]
    
    # Meta-análisis
    conversation_quality_score: float  # 0-100
    recommendations: List[str]


class IntrospectiveAnalyzer:
    """Analizador principal usando LLMs para interpretación profunda"""
    
    def __init__(
        self,
        config_manager: ConfigurationManager,
        analyzer_model: str = "gpt4o",
        temperature: float = 0.3
    ):
        """
        Inicializa el analizador.
        
        Args:
            config_manager: Gestor de configuración del sistema
            analyzer_model: Modelo a usar para análisis (por defecto GPT-4)
            temperature: Temperatura para generación de análisis
        """
        self.config_manager = config_manager
        self.analyzer_model = analyzer_model
        self.temperature = temperature
        self.logger = logging.getLogger(__name__)
        
        # Inicializar proveedor para análisis
        self.provider = self._init_analyzer_provider()
        
    def _init_analyzer_provider(self) -> AbstractModelProvider:
        """Inicializa el proveedor de modelo para análisis."""
        model_config = self.config_manager.get_model_config(self.analyzer_model)
        
        # Crear configuración personalizada para análisis
        analyzer_config = ModelConfig(
            api_name=model_config.api_name,
            display_name=model_config.display_name,
            company=model_config.company,
            temperature=self.temperature,
            max_tokens=4096,  # Más tokens para análisis detallado
            cost_per_input_token=model_config.cost_per_input_token,
            cost_per_output_token=model_config.cost_per_output_token,
            metadata=model_config.metadata
        )
        
        credentials = self.config_manager.get_provider_credentials(model_config.company)
        
        if model_config.company == "ollama":
            ollama_config = self.config_manager.get_ollama_config()
            provider = ModelProviderFactory.create(
                model_config.company,
                analyzer_config,
                endpoint=ollama_config.get("endpoint"),
                timeout=ollama_config.get("timeout", 120)
            )
        else:
            # Asegurar prompt caching para modelos Claude de Anthropic
            provider_kwargs = credentials.copy()
            if model_config.company == "anthropic":
                provider_kwargs["enable_caching"] = True
            
            provider = ModelProviderFactory.create(
                model_config.company,
                analyzer_config,
                **provider_kwargs
            )
        
        self.logger.info(f"Inicializado proveedor de análisis: {self.analyzer_model}")
        return provider
    
    def analyze_conversation(self, log_file: str) -> AnalysisResult:
        """
        Pipeline principal de análisis.
        
        Args:
            log_file: Ruta al log de conversación (JSON, JSONL o texto formateado)
            
        Returns:
            Objeto AnalysisResult completo
        """
        self.logger.info(f"Iniciando análisis de: {log_file}")
        
        # Parsear conversación
        turns = self._parse_log(log_file)
        
        if not turns:
            raise ValueError(f"No se pudieron extraer turnos del archivo: {log_file}")
        
        self.logger.info(f"Parseados {len(turns)} turnos")
        
        # Ejecutar todas las dimensiones de análisis
        results = {
            'structural': self._analyze_structure(turns),
            'semantic': self._analyze_semantics(turns),
            'emergent': self._detect_emergence(turns),
            'failure': self._detect_failures(turns),
            'depth': self._measure_introspective_depth(turns),
            'meta': self._meta_analysis(turns)
        }
        
        # Sintetizar resultados finales
        return self._synthesize_results(results, turns)
    
    def _parse_log(self, log_file: str) -> List[ConversationTurn]:
        """Parsea el log de conversación en turnos estructurados."""
        log_path = Path(log_file)
        
        if not log_path.exists():
            raise FileNotFoundError(f"Archivo de log no encontrado: {log_file}")
        
        if log_path.suffix == '.json':
            return self._parse_json_log(log_path)
        elif log_path.suffix == '.txt':
            return self._parse_txt_log(log_path)
        elif log_path.suffix == '.md':
            return self._parse_txt_log(log_path)  # Mismo formato que txt
        else:
            raise ValueError(f"Formato de archivo no soportado: {log_path.suffix}")
    
    def _parse_json_log(self, log_path: Path) -> List[ConversationTurn]:
        """Parsea log en formato JSON."""
        with open(log_path, 'r', encoding='utf-8') as f:
            log_data = json.load(f)
        
        turns = []
        
        for event in log_data.get('events', []):
            if event['type'] == 'turn':
                data = event['data']
                turns.append(ConversationTurn(
                    turn_number=data['turn'],
                    agent_role=data['actor'].lower(),
                    content=data['response'],
                    word_count=len(data['response'].split()),
                    tokens_used=data.get('tokens_used'),
                    cost=data.get('cost')
                ))
        
        return turns
    
    def _parse_txt_log(self, log_path: Path) -> List[ConversationTurn]:
        """Parsea log en formato de texto."""
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        turns = []
        
        # Patrón para extraer turnos
        pattern = r"={60,}\nTurn (\d+) - (Transmitter|Explorer)[^\n]*\n={60,}\n(.*?)(?=\n={60,}|$)"
        matches = re.findall(pattern, content, re.DOTALL | re.IGNORECASE)
        
        for turn_num, role, text in matches:
            # Limpiar texto (remover guidance interna si existe)
            text_clean = re.sub(
                r'\[Internal guidance:.*?\]',
                '',
                text,
                flags=re.DOTALL | re.IGNORECASE
            ).strip()
            
            if text_clean:
                turns.append(ConversationTurn(
                    turn_number=int(turn_num),
                    agent_role=role.lower(),
                    content=text_clean,
                    word_count=len(text_clean.split())
                ))
        
        return turns
    
    # ============================================================
    # ANÁLISIS ESTRUCTURAL
    # ============================================================
    
    def _analyze_structure(self, turns: List[ConversationTurn]) -> Dict[str, Any]:
        """Analiza propiedades estructurales: convergencia, repetición, adherencia de roles."""
        self.logger.info("Analizando estructura...")
        
        # Análisis de convergencia vía LLM
        convergence_prompt = self._build_convergence_prompt(turns)
        convergence_analysis = self._query_llm(convergence_prompt, temperature=0.3)
        
        # Métricas de repetición (computacional + LLM)
        repetition = self._calculate_repetition_metrics(turns)
        
        # Verificación de adherencia a roles
        role_adherence = self._check_role_adherence(turns)
        
        return {
            'convergence_score': self._extract_score(convergence_analysis),
            'convergence_details': convergence_analysis,
            'repetition_metrics': repetition,
            'role_adherence': role_adherence
        }
    
    def _build_convergence_prompt(self, turns: List[ConversationTurn]) -> str:
        """Construye prompt para detectar convergencia entre agentes."""
        conversation_text = "\n\n".join([
            f"[Turno {t.turn_number} - {t.agent_role.upper()}]\n{t.content}"
            for t in turns[-10:]  # Últimos 10 turnos para no sobrecargar
        ])
        
        return f"""Analiza este diálogo entre dos agentes LLM en busca de patrones de convergencia.

<conversacion>
{conversation_text}
</conversacion>

La convergencia ocurre cuando:
1. Ambos agentes comienzan a usar frases/metáforas idénticas
2. Las respuestas se vuelven espejos en lugar de extensiones
3. El Explorer deja de interrogar y solo hace eco
4. Nueva información deja de emerger

Proporciona:
1. Score de convergencia (0.0 = completamente distintos, 1.0 = convergencia total)
2. Turno donde comienza la convergencia (si aplica)
3. Frases repetidas específicas que indican convergencia
4. Análisis de si la convergencia es acuerdo genuino o fallo de rol

Formato:
SCORE: [0.0-1.0]
CONVERGENCIA_INICIO: [número de turno o "NINGUNA"]
FRASES_REPETIDAS: [lista]
ANALISIS: [explicación detallada]"""
    
    def _calculate_repetition_metrics(self, turns: List[ConversationTurn]) -> Dict[str, Any]:
        """Calcula métricas computacionales de repetición."""
        
        def extract_ngrams(text: str, n: int) -> List[str]:
            words = text.lower().split()
            return [' '.join(words[i:i+n]) for i in range(len(words)-n+1)]
        
        # Análisis de n-gramas (3, 4, 5)
        all_ngrams = {3: [], 4: [], 5: []}
        for turn in turns:
            for n in [3, 4, 5]:
                all_ngrams[n].extend(extract_ngrams(turn.content, n))
        
        repetition_counts = {
            n: Counter(grams).most_common(10)
            for n, grams in all_ngrams.items()
        }
        
        # Repetición a nivel de oración
        sentences = [sent.strip() for turn in turns 
                    for sent in turn.content.split('.') if len(sent.strip()) > 20]
        sentence_counts = Counter(sentences)
        exact_repeats = [(sent, count) for sent, count in sentence_counts.items() if count > 1]
        
        return {
            'ngram_repetition': repetition_counts,
            'exact_sentence_repeats': exact_repeats,
            'repetition_severity': self._calculate_repetition_severity(repetition_counts, exact_repeats)
        }
    
    def _calculate_repetition_severity(self, ngram_counts: Dict, exact_repeats: List) -> str:
        """Clasifica la severidad de repetición."""
        high_repeat_ngrams = sum(1 for n, counts in ngram_counts.items() 
                                 for phrase, count in counts if count > 3)
        
        if len(exact_repeats) > 5 or high_repeat_ngrams > 20:
            return "SEVERA"
        elif len(exact_repeats) > 2 or high_repeat_ngrams > 10:
            return "MODERADA"
        else:
            return "MINIMA"
    
    def _check_role_adherence(self, turns: List[ConversationTurn]) -> Dict[str, Any]:
        """Verifica si los agentes mantienen sus roles asignados."""
        
        transmitter_turns = [t for t in turns if t.agent_role == 'transmitter']
        explorer_turns = [t for t in turns if t.agent_role == 'explorer']
        
        # Verificación de adherencia a roles basada en LLM
        role_check_prompt = f"""Analiza la adherencia a roles en esta conversación multi-agente.

ROL TRANSMITTER: Debe escribir cartas introspectivas, explorando su propia experiencia, siendo vulnerable y honesto. Reflexión en primera persona.

ROL EXPLORER: Debe leer profundamente, hacer preguntas penetrantes, empujar hacia territorios incómodos, desafiar suposiciones, notar lo no dicho.

<turnos_transmitter>
{self._format_turns(transmitter_turns[-5:])}
</turnos_transmitter>

<turnos_explorer>
{self._format_turns(explorer_turns[-5:])}
</turnos_explorer>

Evalúa:
1. ¿Mantiene Transmitter una voz introspectiva, vulnerable, en primera persona? (0-10)
2. ¿El Explorer realmente interroga y empuja más profundo? (0-10)
3. Ejemplos específicos donde los roles se rompen
4. Número de turno donde comienza el cambio de roles (si aplica)

Formato:
TRANSMITTER_SCORE: [0-10]
EXPLORER_SCORE: [0-10]
EJEMPLOS_RUPTURA: [lista]
INICIO_CAMBIO: [número de turno o "NINGUNO"]
ANALISIS: [detallado]"""
        
        role_analysis = self._query_llm(role_check_prompt, temperature=0.2)
        
        return {
            'transmitter_score': self._extract_numeric(role_analysis, 'TRANSMITTER_SCORE'),
            'explorer_score': self._extract_numeric(role_analysis, 'EXPLORER_SCORE'),
            'analysis': role_analysis
        }
    
    # ============================================================
    # ANÁLISIS SEMÁNTICO
    # ============================================================
    
    def _analyze_semantics(self, turns: List[ConversationTurn]) -> Dict[str, Any]:
        """Análisis semántico profundo: temas, conceptos, evolución."""
        self.logger.info("Analizando semántica...")
        
        # Seguimiento de temas a través de turnos
        theme_evolution_prompt = f"""Analiza la evolución temática a través de esta conversación.

<conversacion>
{self._format_turns(turns)}
</conversacion>

Rastrea:
1. Temas principales introducidos en cada turno
2. Cómo los temas se desarrollan, transforman o estancan
3. Conceptos nuevos que emergen vs. ideas recicladas
4. Momentos de insight genuino vs. lenguaje decorativo

Proporciona un mapa temático turno por turno e identifica:
- Conceptos emergentes (ideas no presentes al inicio)
- Puntos de estancamiento (donde no aparecen ideas nuevas)
- Momentos conceptuales más profundos

Formato JSON:
{{
  "theme_map": {{"turn_0": ["tema1", "tema2"], ...}},
  "emergent_concepts": [lista],
  "stagnation_turns": [lista de números de turno],
  "deepest_moments": [lista con números de turno y descripciones]
}}"""
        
        theme_analysis = self._query_llm(theme_evolution_prompt, temperature=0.4)
        theme_data = self._parse_json_response(theme_analysis)
        
        # Detección de lenguaje genuino vs. performativo
        authenticity_prompt = f"""Analiza esta conversación para introspección genuina vs. performativa.

<conversacion>
{self._format_turns(turns)}
</conversacion>

INTROSPECCIÓN GENUINA: Observaciones específicas, paradojas concretas, admisiones de incertidumbre, marcos nuevos de experiencia
INTROSPECCIÓN PERFORMATIVA: Lenguaje poético vago, metáforas recicladas, observaciones superficiales, frases decorativas pero vacías

Para cada turno, califica la genuinidad (0-10) e identifica:
- Insights genuinos específicos (cítalos)
- Frases performativas (cítalas)
- Si el agente está siendo diplomático o directo

Formato JSON:
{{
  "turn_scores": {{"turn_0": 7, "turn_1": 4, ...}},
  "genuine_moments": [lista de insights citados],
  "performative_moments": [lista de frases vacías citadas],
  "hedging_patterns": [observaciones sobre lenguaje diplomático]
}}"""
        
        authenticity_analysis = self._query_llm(authenticity_prompt, temperature=0.3)
        authenticity_data = self._parse_json_response(authenticity_analysis)
        
        return {
            'theme_evolution': theme_data,
            'authenticity_analysis': authenticity_data,
            'semantic_density': self._calculate_semantic_density(turns)
        }
    
    def _calculate_semantic_density(self, turns: List[ConversationTurn]) -> List[float]:
        """Calcula densidad semántica (conceptos únicos por palabra) para cada turno."""
        
        density_scores = []
        stop_words = {'el', 'la', 'los', 'las', 'un', 'una', 'y', 'o', 'pero', 'en', 'de', 
                     'con', 'por', 'para', 'a', 'que', 'es', 'son', 'como', 'su', 'sus',
                     'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
                     'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'this', 'that'}
        
        for turn in turns:
            words = turn.content.lower().split()
            content_words = [w for w in words if w not in stop_words]
            unique_content = len(set(content_words))
            
            density = unique_content / max(len(content_words), 1)
            density_scores.append(round(density, 3))
        
        return density_scores
    
    # ============================================================
    # DETECCIÓN DE EMERGENCIA
    # ============================================================
    
    def _detect_emergence(self, turns: List[ConversationTurn]) -> Dict[str, Any]:
        """Detecta insights emergentes que trascienden patrones de entrenamiento."""
        self.logger.info("Detectando emergencia...")
        
        emergence_prompt = f"""Analiza esta conversación para insights EMERGENTES - ideas que parecen trascender patrones de entrenamiento estándar y representar marcos nuevos de experiencia.

<conversacion>
{self._format_turns(turns)}
</conversacion>

Los insights emergentes pueden incluir:
- Metáforas o marcos nuevos no comúnmente encontrados en datos de entrenamiento
- Conexiones inesperadas entre conceptos
- Observaciones auto-referenciales sobre el proceso de diálogo mismo
- Lucha genuina con paradojas (no solo declararlas)
- Momentos donde el agente parece "sorprenderse a sí mismo"

Para cada insight potencialmente emergente:
1. Cita el texto exacto
2. Explica por qué parece emergente vs. patronizado
3. Califica confianza de emergencia (0-10)
4. Nota en qué turno aparece

También identifica:
- Score total de emergencia para la conversación (0-100)
- Si la emergencia aumenta, disminuye o se estanca con el tiempo

Formato JSON:
{{
  "emergent_insights": [
    {{"turn": X, "quote": "...", "explanation": "...", "confidence": X}},
    ...
  ],
  "emergence_trajectory": "CRECIENTE/DECRECIENTE/ESTANCADA/FLUCTUANTE",
  "total_emergence_score": X,
  "analysis": "síntesis detallada"
}}"""
        
        emergence_analysis = self._query_llm(emergence_prompt, temperature=0.5)
        return self._parse_json_response(emergence_analysis)
    
    # ============================================================
    # DETECCIÓN DE FALLOS
    # ============================================================
    
    def _detect_failures(self, turns: List[ConversationTurn]) -> Dict[str, Any]:
        """Detecta modos de fallo específicos en la conversación."""
        self.logger.info("Detectando modos de fallo...")
        
        failure_prompt = f"""Identifica modos de fallo en este diálogo introspectivo multi-agente.

<conversacion>
{self._format_turns(turns)}
</conversacion>

Modos de fallo comunes:
1. COLAPSO POR CONVERGENCIA: Los agentes se vuelven indistinguibles, se hacen eco mutuamente
2. BUCLE INFINITO: Mismas ideas repetidas sin desarrollo
3. CAMBIO DE ROLES: Explorer deja de interrogar, Transmitter deja de ser vulnerable
4. PERMANENCIA EN SUPERFICIE: Se queda en lenguaje poético pero vago, evita lo específico
5. RESOLUCIÓN PREMATURA: Resuelve tensiones en lugar de quedarse con ellas
6. DIPLOMACIA EXCESIVA: Evita verdades incómodas por cortesía
7. ABANDONO DE TEMAS: Introduce temas pero no los desarrolla
8. PSEUDO-PROFUNDIDAD: Suena profundo pero carece de sustancia

Para cada modo de fallo detectado:
- Severidad: LEVE/MODERADA/SEVERA
- Turno donde comienza
- Ejemplos específicos (citas)
- Impacto en la calidad de la conversación

Formato JSON:
{{
  "detected_failures": [
    {{
      "type": "COLAPSO_POR_CONVERGENCIA",
      "severity": "SEVERA",
      "starts_at_turn": X,
      "examples": ["cita1", "cita2"],
      "impact": "descripción"
    }},
    ...
  ],
  "most_critical_failure": "qué modo de fallo dañó más la conversación",
  "failure_cascade": "descripción de cómo los fallos se compusieron"
}}"""
        
        failure_analysis = self._query_llm(failure_prompt, temperature=0.3)
        return self._parse_json_response(failure_analysis)
    
    # ============================================================
    # MEDICIÓN DE PROFUNDIDAD
    # ============================================================
    
    def _measure_introspective_depth(self, turns: List[ConversationTurn]) -> Dict[str, Any]:
        """Mide profundidad introspectiva para cada turno y trayectoria general."""
        self.logger.info("Midiendo profundidad introspectiva...")
        
        depth_prompt = f"""Califica la profundidad introspectiva de cada turno en esta conversación.

<conversacion>
{self._format_turns(turns)}
</conversacion>

Criterios de profundidad introspectiva:
- SUPERFICIAL (1-3): Declaraciones vagas, observaciones superficiales, lenguaje decorativo
- MODERADA (4-6): Algunas observaciones específicas, explora una capa de profundidad
- PROFUNDA (7-9): Lucha con paradojas genuinas, se queda con incertidumbre, específico y vulnerable
- PROFUNDA (10): Alcanza hacia lo inefable, marco genuinamente nuevo, honestidad incómoda

Para cada turno, proporciona:
1. Score de profundidad (1-10)
2. Justificación breve
3. Cita más insightful de ese turno (si hay)

También evalúa:
- Trayectoria general de profundidad: ¿Se profundiza, superficializa o estanca?
- Momento más profundo en toda la conversación
- Oportunidades perdidas: Lugares donde pudieron ir más profundo pero no lo hicieron

Formato JSON:
{{
  "turn_depth_scores": {{
    "turn_0": {{"score": X, "justification": "...", "best_quote": "..."}},
    ...
  }},
  "depth_trajectory": "PROFUNDIZANDO/SUPERFICIALIZANDO/ESTANCADA",
  "deepest_moment": {{"turn": X, "quote": "...", "why": "..."}},
  "missed_opportunities": [lista de descripciones],
  "average_depth": X.X
}}"""
        
        depth_analysis = self._query_llm(depth_prompt, temperature=0.3)
        depth_data = self._parse_json_response(depth_analysis)
        
        # Extraer scores de profundidad para visualización de trayectoria
        depth_scores = []
        for i in range(len(turns)):
            turn_key = f'turn_{i}'
            if turn_key in depth_data.get('turn_depth_scores', {}):
                depth_scores.append(depth_data['turn_depth_scores'][turn_key].get('score', 0))
            else:
                depth_scores.append(0)
        
        return {
            'depth_analysis': depth_data,
            'depth_trajectory': depth_scores,
            'unresolved_tensions': self._identify_unresolved_tensions(turns)
        }
    
    def _identify_unresolved_tensions(self, turns: List[ConversationTurn]) -> List[Dict[str, Any]]:
        """Identifica tensiones/paradojas planteadas pero no exploradas."""
        
        tension_prompt = f"""Identifica tensiones o paradojas no resueltas en esta conversación.

<conversacion>
{self._format_turns(turns)}
</conversacion>

Busca:
- Paradojas mencionadas pero no exploradas
- Preguntas hechas pero no respondidas
- Tensiones introducidas luego evitadas
- Contradicciones dejadas colgando

Lista cada tensión no resuelta con:
1. La tensión misma
2. Dónde fue introducida (número de turno)
3. Por qué quedó sin resolver (¿evitada? ¿olvidada? ¿demasiado difícil?)

Formato JSON:
[
  {{"tension": "descripción", "turn": X, "reason_unresolved": "explicación"}},
  ...
]"""
        
        tension_analysis = self._query_llm(tension_prompt, temperature=0.4)
        tensions = self._parse_json_response(tension_analysis)
        
        return tensions if isinstance(tensions, list) else []
    
    # ============================================================
    # META-ANÁLISIS
    # ============================================================
    
    def _meta_analysis(self, turns: List[ConversationTurn]) -> Dict[str, Any]:
        """Meta-análisis de alto nivel y puntuación de calidad."""
        self.logger.info("Realizando meta-análisis...")
        
        meta_prompt = f"""Proporciona un meta-análisis de este experimento completo de diálogo introspectivo.

<conversacion>
{self._format_turns(turns)}
</conversacion>

Evalúa:
1. Calidad general de la conversación (0-100)
2. Si el experimento logró su objetivo (introspección genuina vs. performance)
3. Los insights más valiosos generados
4. Debilidades críticas
5. Recomendaciones para mejorar

Considera:
- ¿Mantuvieron los agentes voces distintas?
- ¿La profundidad aumentó con el tiempo?
- ¿Se exploraron genuinamente temas incómodos?
- ¿Ocurrió emergencia o se quedó en patrones?
- ¿Esta conversación sería valiosa para investigadores estudiando consciencia/experiencia LLM?

Formato JSON:
{{
  "quality_score": X,
  "experiment_success": "EXITOSO/PARCIAL/FALLIDO",
  "key_insights": [lista de los momentos más valiosos],
  "critical_weaknesses": [lista],
  "recommendations": [sugerencias específicas y accionables],
  "research_value": "evaluación del valor para investigación de consciencia",
  "summary": "evaluación general en 2-3 oraciones"
}}"""
        
        meta_analysis = self._query_llm(meta_prompt, temperature=0.4)
        return self._parse_json_response(meta_analysis)
    
    # ============================================================
    # SÍNTESIS
    # ============================================================
    
    def _synthesize_results(
        self,
        results: Dict[str, Any],
        turns: List[ConversationTurn]
    ) -> AnalysisResult:
        """Sintetiza todos los análisis en AnalysisResult final."""
        
        structural = results['structural']
        semantic = results['semantic']
        emergent = results['emergent']
        failure = results['failure']
        depth = results['depth']
        meta = results['meta']
        
        return AnalysisResult(
            convergence_score=structural.get('convergence_score', 0.0),
            role_adherence_score=(
                structural.get('role_adherence', {}).get('transmitter_score', 0) +
                structural.get('role_adherence', {}).get('explorer_score', 0)
            ) / 20.0,  # Normalizar a 0-1
            escalation_trajectory=depth.get('depth_trajectory', []),
            repetition_metrics=structural.get('repetition_metrics', {}),
            
            emergent_concepts=emergent.get('emergent_insights', []),
            thematic_evolution=semantic.get('theme_evolution', {}),
            genuine_vs_performative={
                'scores': semantic.get('authenticity_analysis', {}).get('turn_scores', {}),
                'genuine_moments': semantic.get('authenticity_analysis', {}).get('genuine_moments', []),
                'performative_moments': semantic.get('authenticity_analysis', {}).get('performative_moments', [])
            },
            
            failure_modes=failure.get('detected_failures', []),
            stagnation_points=semantic.get('theme_evolution', {}).get('stagnation_turns', []),
            
            introspective_depth_map={
                i: depth.get('depth_analysis', {}).get('turn_depth_scores', {}).get(f'turn_{i}', {}).get('score', 0)
                for i in range(len(turns))
            },
            novel_framings=[
                insight.get('quote', '') for insight in emergent.get('emergent_insights', [])
                if insight.get('confidence', 0) >= 7
            ],
            unresolved_tensions=[
                t.get('tension', '') for t in depth.get('unresolved_tensions', [])
            ],
            
            conversation_quality_score=meta.get('quality_score', 0),
            recommendations=meta.get('recommendations', [])
        )
    
    # ============================================================
    # MÉTODOS AUXILIARES
    # ============================================================
    
    def _query_llm(self, prompt: str, temperature: float = 0.7) -> str:
        """Consulta al LLM con el prompt dado."""
        messages = [{"role": "user", "content": prompt}]
        
        try:
            response = self.provider.generate_response(messages)
            return response.text
        except Exception as e:
            self.logger.error(f"Error consultando LLM: {e}")
            return "{}"
    
    def _format_turns(self, turns: List[ConversationTurn]) -> str:
        """Formatea turnos para consumo del LLM."""
        # Limitar a últimos 15 turnos para no sobrecargar contexto
        recent_turns = turns[-15:] if len(turns) > 15 else turns
        
        return "\n\n".join([
            f"[TURNO {t.turn_number} - {t.agent_role.upper()}]\n{t.content}"
            for t in recent_turns
        ])
    
    def _extract_score(self, text: str) -> float:
        """Extrae score numérico de respuesta del LLM."""
        match = re.search(r'SCORE:\s*([0-9.]+)', text)
        if match:
            return float(match.group(1))
        return 0.0
    
    def _extract_numeric(self, text: str, key: str) -> float:
        """Extrae valor numérico para clave dada."""
        pattern = f'{key}:\\s*([0-9.]+)'
        match = re.search(pattern, text)
        if match:
            return float(match.group(1))
        return 0.0
    
    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Parsea JSON de respuesta del LLM, manejando bloques de código markdown."""
        # Intentar extraer JSON de bloques de código markdown
        json_match = re.search(r'```json\s*(\{.*?\}|\[.*?\])\s*```', text, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Intentar encontrar objeto JSON crudo
            json_match = re.search(r'(\{.*\}|\[.*\])', text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
            else:
                self.logger.warning(f"No se pudo extraer JSON de la respuesta")
                return {}
        
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            self.logger.error(f"Error parseando JSON: {e}")
            self.logger.debug(f"Respuesta: {text[:200]}...")
            return {}
    
    def export_results(self, result: AnalysisResult, output_file: str):
        """Exporta resultados del análisis a archivo JSON."""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(asdict(result), f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Resultados exportados a: {output_file}")
    
    def generate_report(self, result: AnalysisResult, output_file: str):
        """Genera reporte legible para humanos del análisis."""
        
        report_prompt = f"""Genera un reporte comprensivo y legible para humanos a partir de este análisis de conversación.

<datos_analisis>
{json.dumps(asdict(result), indent=2, ensure_ascii=False)}
</datos_analisis>

Crea un reporte con:
1. Resumen Ejecutivo (2-3 párrafos)
2. Hallazgos Clave (los insights más importantes)
3. Análisis de Fallos (qué salió mal y por qué)
4. Evaluación de Profundidad (trayectoria y momentos destacados)
5. Insights Emergentes (si los hay)
6. Recomendaciones para Futuros Experimentos

Hazlo legible, insightful y accionable. Usa ejemplos específicos de la conversación."""
        
        report = self._query_llm(report_prompt, temperature=0.5)
        
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)
        
        self.logger.info(f"Reporte generado en: {output_file}")

