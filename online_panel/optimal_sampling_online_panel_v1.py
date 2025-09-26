#Jonathan Eggleston 
#last updated 9 17 25

#Code for creating optimal sampling rates under anticipated nonresponse.  This set of code is for an online panel


import numpy as np
import math
from scipy.optimize import minimize, basinhopping
from scipy.special import expit


#support functions first
#these support funcitons won't be as documented as the main function

def callback(x, f, accepted):
    """Callback function called after each basinhopping iteration"""
    print(f"Iteration: Solution {x}, Objective {f}, Accepted: {accepted}")

#get the annuity parameter.  That is, if you have a pot of money at time 0 and live for T years
#how do you spread the money out over time
#update 9 17 25 fixed error in equation for this formula
def gen_annuity_parameter(interest_rate_in,n_t_in):
    annuity_out = interest_rate_in / (1 - (1+interest_rate_in)**(-n_t_in) )
    return annuity_out


#total cost in a stratum per case
def expected_cost_per_case_stratum_h(h_in: int,
                            n_topical_in: int,
                            interest_rate_in: float,
                            n_t_in: int,
                            response_rate_baseline_in: list[float],
                            response_rate_topical_in: list[list[float]],
                            cost_per_respondent_baseline_in: list[float], 
                            cost_per_nonrespondent_baseline_in: list[float],
                            cost_per_inelig_in: list[float],
                            inelig_rate_in: list[float],
                            cost_per_respondent_topical_in: list[list[float]], 
                            cost_per_nonrespondent_topical_in: list[list[float]],
                            ):
    
    annuity_factor = gen_annuity_parameter(interest_rate_in,n_t_in)
    
    cost_baseline_per_case =(response_rate_baseline_in[h_in]*(1.0-inelig_rate_in[h_in])*cost_per_respondent_baseline_in[h_in] + 
                (1-response_rate_baseline_in[h_in])*(1.0-inelig_rate_in[h_in])*cost_per_nonrespondent_baseline_in[h_in] + 
                inelig_rate_in[h_in]*cost_per_inelig_in[h_in])
            
    
            
    cost_topical_per_case = 0
    for p in range(0,n_topical_in):
        cost_topical_per_case = cost_topical_per_case +  (response_rate_topical_in[p][h_in]*cost_per_respondent_topical_in[p][h_in] + 
            (1-response_rate_topical_in[p][h_in])*cost_per_nonrespondent_topical_in[p][h_in] )
    
    #now multiply baseline cost by discount factor, and the topical cost by the probability a sampled case is a respondent
    cost_per_case = annuity_factor * cost_baseline_per_case + response_rate_baseline_in[h_in]*(1.0-inelig_rate_in[h_in])*cost_topical_per_case
    
    return cost_per_case

#for replenishment cases, get an expected cost for only the topical cost
def expected_cost_per_returning_case_stratum_h(h_in: int,
                            n_topical_in: int,
                            response_rate_topical_in: list[list[float]],
                            cost_per_respondent_topical_in: list[list[float]], 
                            cost_per_nonrespondent_topical_in: list[list[float]],
                            ):
    

            
    cost_topical_per_case = 0
    for p in range(0,n_topical_in):
        cost_topical_per_case = cost_topical_per_case +  (response_rate_topical_in[p][h_in]*cost_per_respondent_topical_in[p][h_in] + 
            (1-response_rate_topical_in[p][h_in])*cost_per_nonrespondent_topical_in[p][h_in] )

    return cost_topical_per_case

          
def expected_cost_stratum_h(h_in: int,
                            n_sampled_in: float,
                            n_topical_in: int,
                            interest_rate_in: float,
                            n_t_in: int,
                            response_rate_baseline_in: list[float],
                            response_rate_topical_in: list[float],
                            cost_per_respondent_baseline_in: list[float], 
                            cost_per_nonrespondent_baseline_in: list[float],
                            cost_per_inelig_in: list[float],
                            inelig_rate_in: list[float],
                            cost_per_respondent_topical_in: list[list[float]], 
                            cost_per_nonrespondent_topical_in: list[list[float]],
                            inital_sample_for_replenishment_in: list[int]=None
                            ):
                                                               
    cost_per_case = expected_cost_per_case_stratum_h(
                        h_in = h_in,
                        n_topical_in = n_topical_in,
                        interest_rate_in = interest_rate_in,
                        n_t_in = n_t_in,
                        response_rate_baseline_in = response_rate_baseline_in,
                        response_rate_topical_in = response_rate_topical_in,
                        cost_per_respondent_baseline_in = cost_per_respondent_baseline_in, 
                        cost_per_nonrespondent_baseline_in = cost_per_nonrespondent_baseline_in,
                        cost_per_inelig_in = cost_per_inelig_in,
                        inelig_rate_in=  inelig_rate_in,
                        cost_per_respondent_topical_in= cost_per_respondent_topical_in, 
                        cost_per_nonrespondent_topical_in = cost_per_nonrespondent_topical_in
                        )
    
    total_strata_cost = n_sampled_in*cost_per_case
    
    if inital_sample_for_replenishment_in is not None:
        cost_per_returning_case = expected_cost_per_returning_case_stratum_h(
                    n_topical_in = n_topical_in,
                    h_in = h_in,
                    response_rate_topical_in = response_rate_topical_in,
                    cost_per_respondent_topical_in= cost_per_respondent_topical_in, 
                    cost_per_nonrespondent_topical_in = cost_per_nonrespondent_topical_in
                    )
        
        total_strata_cost =  total_strata_cost + inital_sample_for_replenishment_in[h_in]*cost_per_returning_case
    
    
    return total_strata_cost


#function for assigning a budget from a set number of sampled cases  
#I believe it is arbitrary how the total discounted cost is divided between
#baseline and variable cost, but have a parameter that controls 
#how the division works
def gen_budget(n_sampled_in:  list[float],
                            n_topical_in: int,
                            interest_rate_in: float,
                            n_t_in: int,
                            response_rate_baseline_in: list[float],
                            response_rate_topical_in: list[float],
                            cost_per_respondent_baseline_in: list[float], 
                            cost_per_nonrespondent_baseline_in: list[float],
                            cost_per_inelig_in: list[float],
                            inelig_rate_in: list[float],
                            cost_per_respondent_topical_in: list[list[float]], 
                            cost_per_nonrespondent_topical_in: list[list[float]],
                            inital_sample_for_replenishment_in: list[int]=None,
                            division_baseline_vs_topical_cost: float=.5
                            ):
    
    total_discounted_cost=0
    for h in range(0,len(n_sampled_in)):
        cost_strata_h=expected_cost_stratum_h(h_in=h,
                                n_sampled_in=n_sampled_in[h],
                                n_topical_in=n_topical_in,
                                interest_rate_in= interest_rate_in,
                                n_t_in=n_t_in,
                                response_rate_baseline_in=response_rate_baseline_in,
                                response_rate_topical_in=response_rate_topical_in,
                                cost_per_respondent_baseline_in=cost_per_respondent_baseline_in, 
                                cost_per_nonrespondent_baseline_in=cost_per_nonrespondent_baseline_in,
                                cost_per_inelig_in=cost_per_inelig_in,
                                inelig_rate_in=inelig_rate_in,
                                cost_per_respondent_topical_in=cost_per_respondent_topical_in, 
                                cost_per_nonrespondent_topical_in=cost_per_nonrespondent_topical_in,
                                inital_sample_for_replenishment_in=inital_sample_for_replenishment_in
                                )
        
        total_discounted_cost = total_discounted_cost + cost_strata_h
    
    
    annuity_factor = gen_annuity_parameter(interest_rate_in,n_t_in)

    #now split discounted cost between baseline and topical
    budget_baseline = total_discounted_cost*division_baseline_vs_topical_cost/annuity_factor
    budget_topical  = total_discounted_cost*(1-division_baseline_vs_topical_cost)
    
    return budget_baseline,budget_topical
    

#get the variance components conditional for a stratum conditional on a number of respondents
def variance_var_v_stratum_h(n_resp_in: float,
                             strata_size_adjusted_in: float,
                             variance_in: float ):
    return  (strata_size_adjusted_in**2)*(variance_in)/n_resp_in


#function for getting the number of respondents per simulated sample, this has two parts
#1) take the floor of the continuous variable, and sum that up for each simulated sample
#2) take the remainder and multiply it by the stratum response rate. Do this to help 
#smooth the estimator.  This ensures that even if the n_sampled changes by a very small
#amount, the number of respondents will change slightly for each simulated sample
def n_resp_per_stratum_sim(p_in: int,
                           h_in: int,
                           s_in: int,
                           n_sampled_in: float,
                           response_rate_baseline_in: list[float],
                           response_rate_topical_in: list[list[float]],
                           resp_indicator_baseline_fixed_in: list[int] ,
                           resp_indicator_topical_fixed_in: list[list[int]],
                           n_resp_old_sample_in: list[list[list[int]]]=None ):
    
    
    
    #get number in the baseline from the number sampled
    fraction_respondent_baseline = (n_sampled_in % 1)*response_rate_baseline_in[h_in]
    main_count_baseline = float(np.sum(resp_indicator_baseline_fixed_in[:int(n_sampled_in),h_in,s_in],axis=None))

    n_baseline =  main_count_baseline +  fraction_respondent_baseline
    
    #given the baseline number of respondents, get the number from the topical
    fraction_respondent_topical = (n_baseline % 1)*response_rate_topical_in[p_in][h_in]
    main_count_topical = float(np.sum(resp_indicator_topical_fixed_in[p_in][:int(n_baseline),h_in,s_in],axis=None))

    #if doing replenishment analysis, add people from the initial sample
    if n_resp_old_sample_in is not None:
        main_count_topical = main_count_topical + n_resp_old_sample_in[p_in][s_in][h_in]
    
    
    n_topical =  main_count_topical +  fraction_respondent_topical
    
    return n_topical

#do similar exercise for domain estimates
#this can stay the same as the cross-sectional case
def n_resp_per_domain_sim(p_in: int,
                          v_in: int,
                          h_in: int,
                          s_in: int,
                          n_resp_in: float,
                          domain_freq_in: list[list[float]],
                          domain_indicator_fixed_in: list[int]):
    
    fraction_domain = (n_resp_in % 1)*domain_freq_in[p_in][v_in][h_in]
    
    main_count = float(np.sum(domain_indicator_fixed_in[p_in][v_in,:int(n_resp_in),h_in,s_in],axis=None))
    
    return main_count+fraction_domain

#get an effective stratum size if doing domain analysis.   The setup here is 
#with an estimator where the domain size is unknown a priori, so the weights that each stratum
#mean is given may vary between simulated samples

#9 17 25, made update to make domain size known ahead of time, given I realized
#I was likely messing up variance calculation with making it random before

def adjust_domain_size(domain_freq_in: list[float],
                       strata_size_in: list[float],
                       n_strata_in: int):

    
    new_size=[None]*n_strata_in
    for h in range(0,n_strata_in):
        new_size[h] = strata_size_in[h]*domain_freq_in[h]
    
    denominator = sum(new_size)
    new_size = [x / denominator for x in new_size]
        
    return new_size


#adjust stratum size for ineligibles
def adjust_strata_size_inelig(strata_size_in: list[float],
                              inelig_rate_in: list[float],
                              n_strata_in: int):

    
    new_size=[None]*n_strata_in
    for h in range(0,n_strata_in):
        new_size[h] = strata_size_in[h]*(1.0-inelig_rate_in[h])
    
    denominator = sum(new_size)
    new_size = [x / denominator for x in new_size]
        
    return new_size

#get the size of the last stratum from figuring how much money is left over for this stratum
#input vector needs to be of size n_strata-1
def get_size_last_stratum(  n_vec_short: list[float], 
                            total_vc_budget_baseline_in: float,
                            total_vc_budget_topical_in: float,
                            n_strata_in: int,
                            n_topical_in: int,
                            interest_rate_in: float,
                            n_t_in: int,
                            response_rate_baseline_in: list[float],
                            response_rate_topical_in: list[list[float]],
                            cost_per_respondent_baseline_in: list[float], 
                            cost_per_nonrespondent_baseline_in: list[float],
                            cost_per_inelig_in: list[float],
                            inelig_rate_in: list[float],
                            cost_per_respondent_topical_in: list[list[float]], 
                            cost_per_nonrespondent_topical_in: list[list[float]],
                            inital_sample_for_replenishment_in: list[int]=None):

    annuity_factor = gen_annuity_parameter(interest_rate_in,n_t_in)      
    
                                                               
    total_budget_cur = total_vc_budget_baseline_in*annuity_factor + total_vc_budget_topical_in
    for h in range(0,n_strata_in-1):
        total_budget_cur =  total_budget_cur - expected_cost_stratum_h(
                                        h_in = h,
                                        n_sampled_in=n_vec_short[h],
                                        n_topical_in = n_topical_in,
                                        interest_rate_in = interest_rate_in,
                                        n_t_in = n_t_in,
                                        response_rate_baseline_in = response_rate_baseline_in,
                                        response_rate_topical_in = response_rate_topical_in,
                                        cost_per_respondent_baseline_in = cost_per_respondent_baseline_in, 
                                        cost_per_nonrespondent_baseline_in = cost_per_nonrespondent_baseline_in,
                                        cost_per_inelig_in = cost_per_inelig_in,
                                        inelig_rate_in=  inelig_rate_in,
                                        cost_per_respondent_topical_in= cost_per_respondent_topical_in, 
                                        cost_per_nonrespondent_topical_in = cost_per_nonrespondent_topical_in,
                                        inital_sample_for_replenishment_in = inital_sample_for_replenishment_in
                                        )
    
    #if doing a replenishment sample, the cost of sampling the replenishment
    if inital_sample_for_replenishment_in is not None:
        cost_per_case = expected_cost_per_returning_case_stratum_h(
                                            h_in = n_strata_in-1,
                                            n_topical_in = n_topical_in,
                                            response_rate_topical_in = response_rate_topical_in,
                                            cost_per_respondent_topical_in= cost_per_respondent_topical_in, 
                                            cost_per_nonrespondent_topical_in = cost_per_nonrespondent_topical_in
                                            ) 
        
        total_budget_cur =  total_budget_cur -cost_per_case*inital_sample_for_replenishment_in[n_strata_in-1]

    cost_per_case_last_stratum = expected_cost_per_case_stratum_h(
                                        h_in = n_strata_in-1,
                                        n_topical_in = n_topical_in,
                                        interest_rate_in = interest_rate_in,
                                        n_t_in = n_t_in,
                                        response_rate_baseline_in = response_rate_baseline_in,
                                        response_rate_topical_in = response_rate_topical_in,
                                        cost_per_respondent_baseline_in = cost_per_respondent_baseline_in, 
                                        cost_per_nonrespondent_baseline_in = cost_per_nonrespondent_baseline_in,
                                        cost_per_inelig_in = cost_per_inelig_in,
                                        inelig_rate_in=  inelig_rate_in,
                                        cost_per_respondent_topical_in= cost_per_respondent_topical_in, 
                                        cost_per_nonrespondent_topical_in = cost_per_nonrespondent_topical_in
                                        )
        
    n_last_stratum = total_budget_cur/cost_per_case_last_stratum
    
    return n_last_stratum



#now for the function of calculating optimal sampling rates for an online-panel
def optimal_sampling_online_panel(
    n_strata: int, 
    n_topical: int,
    strata_size: list[float], #proportion of population in this strata.  Need to sum to one
    inelig_rate: list[float], #ineligibity rate, the vacant/delete rate, for example
    response_rate_baseline: list[float], #each element should be between 0 and 1
    response_rate_topical: list[list[float]], #each element should be between 0 and 1
    cost_per_respondent_baseline: list[float],
    cost_per_respondent_topical: list[list[float]],
    cost_per_nonrespondent_baseline: list[float],
    cost_per_nonrespondent_topical: list[list[float]],
    cost_per_inelig: list[float],
    n_sampled_cases_for_budget: list[float], #using a pre-set number of cases for getting the budget, then from this budget figure out the optical number of cases
    n_vars: list[int], #number of dependent variables of interest per topical
    domain_var: list[list[bool]], #indicates whether this is a mean calculated on a subset of respondent
    mean_param: list[list[float]], #mean of each variable by stratum.  First index is the variable, second index is strata indicator
    variance_param: list[list[float]],
    domain_freq_param: list[list[float]], #for domain variable, this gives the percentages of the population that falls into this domain, by strata
    importance_weight: list[list[float]], #indicates the weight assigned to the variance of each mean.  Should sum to one
    n_t: int, #number of time periods they survey goes on for
    interest_rate: float, #interest rate at which debt gross or savings acrue 
    n_sim:int=100, #number of simulated samples. The number of respondents is a random variable, so the simulation accounts for uncertainty in the number of respondents
    scale_factor:float=100000, #control how much to increase objective function value by.   If seems to be having convergence issues due to gradient having small values, then increase this parameter
    optimization_method:str='L-BFGS-B', #method for scipy minimization.  Found L-BFGS-B was most reliable, but can change to test robustness of convergence
    optimization_eps:float=0.01, #step size for numerical derivatives.  Found a larger step size resulted in more reliable convergence
    fix_seed:bool=True,
    seed_no:int=10,
    n_iter_basinhopping:int=50,
    perturb_val_basinhopping:float=0.02,
    start_far_away_solution: bool=False,
    inital_sample_for_replenishment: list[int]=None) -> dict:
    
    """"
    Function for doing stratified sampling for an online panel.   The full details on this paper are described in a Census working paper
    "Optimal Stratified Sampling for Online Panel" by Jonathan Eggleston that as of 3/20/25 is still in draft form and has not been released yet

    similar framework as  mendelson and elliott (2024) "OPTIMAL ALLOCATION UNDER ANTICIPATED NONRESPONSE" JSSAM https://doi.org/10.1093/jssam/smae020
    This paper provides an analytical solution for stratified sampling where one is interested in the mean of only one-variable
    that is in-universe for all observations.  

    This code has the same setup but for handling multiple outcome variables, some of which may be means
    for particualr domains/subgroups.   This particular code for online panels as well

    Doing numerical optimization similar to what is described in Valliant et al. (2018):
    Valliant R., Dever J. A., Kreuter F. (2018), Practical Tools for Designing and Weighting Survey Samples (2nd ed.), New York, NY: Springer.

    Uses minimization from SciPy 

    Parameters
    ----------
    n_strata: int
        Number of Strata
        
    n_topical: int
        Number of topical surveys for the panel
        
    strata_size: list[float]
        Proportion of population in this strata.  Need to sum to one
        
    inelig_rate: list[float]
        Ineligibity rate.  Which is the vacant/delete rate, for example
        
    response_rate_baseline: list[float]
        Each element should be between 0 and 1
    
    response_rate_topical: list[list[float]]
        Each element should be between 0 and 1
    
    cost_per_respondent_baseline: list[float]
    
    cost_per_respondent_topical: list[list[float]]
    
    cost_per_nonrespondent_baseline: list[float]
    
    cost_per_nonrespondent_topical: list[list[float]]
    
    cost_per_inelig: list[float]
    
    n_sampled_cases_for_budget: list[float]
        using a pre-set number of cases for getting the budget, then from this budget figure out the optimal number of cases
    
    n_vars: list[int]
        number of dependent variables of interest per topical
        
    domain_var: list[list[bool]]
        indicates whether this is a mean calculated on a subset of respondent
        
    mean_param: list[list[float]]
        mean of each variable by stratum.  First index is the variable, second index is strata indicator
        
    variance_param: list[list[float]]
    
    domain_freq_param: list[list[float]]
        for domain variable, this gives the percentages of the population that falls into this domain, by strata
        
    importance_weight: list[list[float]]
        indicates the weight assigned to the variance of each mean.  Should sum to one
        
    n_t: int
        number of time periods the survey goes on for
        
    interest_rate: float
        interest rate at which debt grows or savings acrue 
        
    n_sim: int, default 100
        number of simulated samples. The number of respondents is a random variable, so the simulation accounts for uncertainty in the number of respondents
    
    scale_factor: float, defult 100000
        control how much to increase objective function value by.  This parameter should not need to be changed.
        seems to be having convergence issues due to gradient having small values, then increase this parameter
        
    optimization_method: str='L-BFGS-B'
        method for scipy minimization for the local minimizer.  Found L-BFGS-B was most reliable, but can change to test robustness of convergence
    
    optimization_eps:float=0.01
        step size for numerical derivatives.  Found a larger step size resulted in more reliable convergence, given the
        simulator have some smoothing properties but might not be that smooth
        
    fix_seed: bool, default True
        For fixing the numpy seed so that the same solution is reached 
        
    seed_no: int, defult 10
        The seed to use for fixing the seed.  Change it if want to see if solution
        Is robust to changing the seed
        
    n_iter_basinhopping: int, default 50
        Number of iterations for the global maximizing algorithm. 

    perturb_val_basinhopping: int, default=0.02
        value to pertburb a local solution by in order to get unstuck and find a bettter solution.
        
    start_far_away_solution: bool, default False
        This controls the starting value.  If False, then start at the n_sampled_cases_for_budget guess
        If True, then start at a value where most of the sample is allocated to the last strata
        I suggest running the algortihm twice, one where this parameter is True and another where its False
        And seeing if the solutions are similar
    
    inital_sample_for_replenishment: list[int], defult None
        If doing this analysis for a replenishment sample, then specify the starting number of
        cases
        
    Returns
    -------
    A dictionary that contains the following elements: 

    optimal_strata_n: list[float]
        Optimal number of sampled cases in each strata, based on the budget determined
        from the n_sampled_cases_for_budget input parameter
        
    optimal_strata_pct: list[float]
        Optimal sampling expressed in terms of the percent of the sample 
        that falls in a given strata
        
    mean_se:  list[list[float]]
        The estimated standard error of each estimate
        
    mean_se_pct_improved:  float
        Estimate on how much the optimal sampling rates improve precision over the allocation specified
        in the n_sampled_cases_for_budget input parameter
        
    
    n_respondents_expected: list[float]
        Number of respondents expected for each topical
    
    n_domain_expected: list[list[float]]
        For the domain means, the number of respondents expected in each domain
    
    optimization_message: message
        The saved scipy solution message from the global maximizer
    
    function_value: function_value
        The function value.  If run problem multiple times, this tells you which one 
        Is the actual minima
    
    pct_reduce_budget: float
        Estimate on how much the optimal sampling rate improve the budget

    """
    if fix_seed:
        np.random.seed(seed_no)

    #construct the budget
    total_vc_budget_baseline,total_vc_budget_topical = gen_budget(
                            n_sampled_in=n_sampled_cases_for_budget,
                            n_topical_in=n_topical,
                            interest_rate_in=interest_rate,
                            n_t_in=n_t,
                            response_rate_baseline_in=response_rate_baseline,
                            response_rate_topical_in=response_rate_topical,
                            cost_per_respondent_baseline_in=cost_per_respondent_baseline, 
                            cost_per_nonrespondent_baseline_in=cost_per_nonrespondent_baseline,
                            cost_per_inelig_in=cost_per_inelig,
                            inelig_rate_in=inelig_rate,
                            cost_per_respondent_topical_in=cost_per_respondent_topical, 
                            cost_per_nonrespondent_topical_in=cost_per_nonrespondent_topical,
                            inital_sample_for_replenishment_in= inital_sample_for_replenishment,
                            division_baseline_vs_topical_cost=.75
                            )
    
    #inner function to get the variance of the mean for variable v
    def get_variance_var_v(v_in:int, #variable number
                           p_in:int, #topical number
                           n_sampled_in: list[float]):

        #running total over all simulated samples
        variance_v=0.0

        for s in range(0,n_sim):
            variance_v_s = 0.0  #init to zero, will add variance from each stratum to this variable
            n_resp =[0.0]*n_strata

            #get number of respondents for this simulation
            for h in range(0,n_strata):
                n_resp[h] = n_resp_per_stratum_sim(p_in=p_in,
                            h_in=h,
                            s_in=s,
                            n_sampled_in=n_sampled_in[h],
                            response_rate_baseline_in =  response_rate_baseline,
                            response_rate_topical_in = response_rate_topical,
                            resp_indicator_baseline_fixed_in = resp_indicator_baseline_fixed,
                            resp_indicator_topical_fixed_in = resp_indicator_topical_fixed,
                            n_resp_old_sample_in = n_resp_old_sample)
                
#            print("number of respondents: " + str(n_resp))
                
            #decide whether to readjust the effective stratum size if doing domain analysis
            if domain_var[p_in][v_in]==True:

                n_domain = [None]*n_strata
                for h in range(0,n_strata):
                    n_domain[h] = n_resp_per_domain_sim(p_in=p_in,
                                                        v_in=v_in,
                                                        h_in=h,
                                                        s_in=s,
                                                        n_resp_in=n_resp[h],
                                                        domain_freq_in=domain_freq_param,
                                                        domain_indicator_fixed_in=domain_indicator_fixed)
   

                new_strata_size = adjust_domain_size(domain_freq_in=domain_freq_param[p_in][v_in],
                                                     strata_size_in=strata_size_elig,
                                                     n_strata_in=n_strata)

                #add stratum variances together
                for h in range(0,n_strata):
                    variance_v_s = variance_v_s +  variance_var_v_stratum_h(
                                                                            n_resp_in=n_domain[h],
                                                                            strata_size_adjusted_in=new_strata_size[h],
                                                                            variance_in=variance_param[p_in][v_in][h])
            else:
                #add stratum variances together
                for h in range(0,n_strata):
                    variance_temp = variance_var_v_stratum_h(
                                                                           n_resp_in=n_resp[h],
                                                                           strata_size_adjusted_in=strata_size_elig[h],
                                                                           variance_in=variance_param[p_in][v_in][h])
                    variance_v_s = variance_v_s + variance_temp
                    
            variance_v = variance_v + variance_v_s
            #done looping over s
        
        #take average over the simulations
        variance_v = variance_v/n_sim
        
        return variance_v

    # Define the objective function minimize
    #Here it is the variance of the estimator.   Doing simulation to calcuate variance
    #for a given number of respondents, the variance is just the standard formula for the variance of a mean,
    #multiplied by the squre of the stratum size.   With simulation, integrate over the distribution of possible number
    #of respondents (and number of respondents in a given domain) to get the desired value
    def objective_function_main(n_vec_in_short):

        #inital guess is a list, but scipy seems to convert it to a numpy array during the optimization
        if isinstance(n_vec_in_short,np.ndarray):
            n_vec_in_short_list= n_vec_in_short.tolist()
        else:
            n_vec_in_short_list = n_vec_in_short

        #get the sample size of the last stratum 
        n_last_stratum = get_size_last_stratum(n_vec_short=n_vec_in_short_list,
                                               total_vc_budget_baseline_in=total_vc_budget_baseline,
                                               total_vc_budget_topical_in=total_vc_budget_topical,
                                               n_strata_in=n_strata,
                                               n_topical_in=n_topical,
                                               interest_rate_in= interest_rate,
                                               n_t_in = n_t,
                                               response_rate_baseline_in=response_rate_baseline,
                                               response_rate_topical_in=response_rate_topical,
                                               cost_per_respondent_baseline_in=cost_per_respondent_baseline,
                                               cost_per_nonrespondent_baseline_in=cost_per_nonrespondent_baseline,
                                               cost_per_inelig_in=cost_per_inelig,
                                               inelig_rate_in = inelig_rate,
                                               cost_per_respondent_topical_in= cost_per_respondent_topical,
                                               cost_per_nonrespondent_topical_in= cost_per_nonrespondent_topical,
                                               inital_sample_for_replenishment_in = inital_sample_for_replenishment
                                               )
        
    
        #if get a negative sample size, return a large number, in case 
        #a global optimizer is testing out this value

        if n_last_stratum<=0 or min(n_vec_in_short_list) <=0:
            sum_variance_out=10E60
        else:
            sum_variance_out = 0.0
            
            n_vec_in_long = n_vec_in_short_list
            n_vec_in_long.append(n_last_stratum)
            
            for p in range(0,n_topical):
                #get the overall mean across strata, used for normalizing and getting the relative variance
                mean_overall=[None]*n_vars[p]
                for v in range(0,n_vars[p]):
                    mean_overall[v]=sum(a * b for a, b in zip(mean_param[p][v], strata_size_elig))

                for v in range(0,n_vars[p]):

                    variance_var_v_unadj =get_variance_var_v(p_in=p,v_in=v, n_sampled_in=n_vec_in_long)
                    

                    #now divide by mean squared to get relative variance.  Also multiply 
                    #by the importance weight
                    sum_variance_out = sum_variance_out + importance_weight[p][v]*variance_var_v_unadj /(mean_overall[v]**2)

        #end if for whether n is negative
        #for final value, multiply by a scale value, discussed earlier to help with convergence issues
        return sum_variance_out*obj_scale_value
    


    #######################################
    #now main start of function

    #do some error checking, can have more checks in the future
    assert abs(sum(strata_size)-1)<=1e-5, "strata sizes should sum to one"
    assert abs(sum(sum(row) for row in importance_weight)-1)<=1e-5, "importance weights should sum to one"

    
    #get maximum size a stratum can be in the optimzation.   Used for creating
    #vectors of random variables that will remain fixed
    max_stratum_size =  int((total_vc_budget_baseline+total_vc_budget_topical) /min(cost_per_respondent_baseline))


    
    #parameter to scale the objective function for the maximization
    #I had converge issues if the objective function value (the weighted sum of variances) returned a value
    #that was too small, so making it larger seems to allow the functions to perform beter
    #make it porportional to sample size since the variance is largely some value divided by n
    #See discussion I posted on https://stackoverflow.com/questions/78813806/scipy-minimization-convergence-problems-for-objective-function-with-small-values
    obj_scale_value = max_stratum_size*n_strata*scale_factor


    #get the strata size after adjusting for ineligibles
    strata_size_elig = adjust_strata_size_inelig( strata_size_in=strata_size,
                                                  inelig_rate_in=inelig_rate,
                                                  n_strata_in=n_strata)

    #product of baseline and topical response rate, used as a parameter in various places
    cumulative_resp_rate =[None]*n_topical
    for p in range(0,n_topical):
        cumulative_resp_rate[p] = [x * y for x, y in zip(response_rate_baseline, response_rate_topical[p])]
    

    

    #first create pre-defined set of respondents. It is known that one needs to do this for simulation
    #since you dont want to draw new random variable for each simulation, the objective function would ossilate
    #and it would not converge
    resp_baseline_probs = np.random.uniform(low=0.0, high=1.0, size=(max_stratum_size,n_strata,n_sim ))
    
    resp_topical_probs =[None]*n_topical
    for p in range(0,n_topical):
        resp_topical_probs[p] = np.random.uniform(low=0.0, high=1.0, size=(max_stratum_size,n_strata,n_sim ))
    

    resp_indicator_baseline_fixed = np.empty([max_stratum_size,n_strata,n_sim],dtype=int)
    for s in range(0,n_sim):
        for h in range(0,n_strata):
            resp_indicator_baseline_fixed[:,h,s] = (resp_baseline_probs[:,h,s] <  response_rate_baseline[h]).astype(int)
      
    
    resp_indicator_topical_fixed=[None]*n_topical
    for p in range(0,n_topical):
        resp_indicator_topical_fixed[p] = np.empty([max_stratum_size,n_strata,n_sim],dtype=int)
        for s in range(0,n_sim):
            for h in range(0,n_strata):

                resp_indicator_topical_fixed[p][:,h,s] =((resp_baseline_probs[:,h,s] <  response_rate_baseline[h]) &
                                             (resp_topical_probs[p][:,h,s] <  response_rate_topical[p][h]) ).astype(int)

    #now if have an initial sample for replenishment, create indicators of whether they will be responding to
    #any of these topicals
    if inital_sample_for_replenishment is None:
        n_resp_old_sample=None
    else:
        n_resp_old_sample=[None]*n_topical
        for p in range(0,n_topical):
            n_resp_old_sample[p]= [None]*n_sim
            resp_indicator_temp = np.empty([max(inital_sample_for_replenishment),n_strata,n_sim],dtype=int)
            
            for s in range(0,n_sim):
                n_resp_old_sample[p][s]= [None]*n_strata
                
                for h in range(0,n_strata):
                    resp_probs_temp = np.random.uniform(low=0.0, high=1.0, size=(inital_sample_for_replenishment[h]))
                    resp_indicator_temp =(resp_probs_temp <  response_rate_topical[p][h] ).astype(int)
                                    
                    #bound from below by 1
                    n_resp_old_sample[p][s][h]= max( resp_indicator_temp.sum(dtype=int),1)
                
                    
    #set the first row to one to ensure there is always one respondent.  This isnt completely legit
    #statistically, but will prevent code from crashing, since always need at least one respondent.
    #mendelson and elliott (2024) have the number of respondents be drawn from a truncated binomial distribution
    #trunctated as 1.  If the response probabilities and number of sampled cases are high enough, this
    #restriction shouldn't make a difference

    resp_indicator_baseline_fixed[0, :,:] = 1
    for p in range(0,n_topical):
        resp_indicator_topical_fixed[p][0, :,:] = 1
        

        
    #now pre-define who is in domains
    domain_probs =[None]*n_topical
    
    if inital_sample_for_replenishment is None:
        max_domain_size = max_stratum_size
    else:
        max_domain_size = max_stratum_size + max(inital_sample_for_replenishment)
    
    
    
    for p in range(0,n_topical):
        domain_probs[p] = np.random.uniform(low=0.0, high=1.0, size=(n_vars[p],max_domain_size,n_strata,n_sim ))

    domain_indicator_fixed =[None]*n_topical
    for p in range(0,n_topical):
        domain_indicator_fixed[p] = np.empty([n_vars[p],max_domain_size,n_strata,n_sim],dtype=int)
        
        for v in range(0,n_vars[p]):
            if domain_var[p][v]==True:
                for s in range(0,n_sim):
                    for h in range(0,n_strata):

                        domain_indicator_fixed[p][v,:,h,s] = (domain_probs[p][v,:,h,s] < domain_freq_param[p][v][h]).astype(int)

                    #set the first row to one to ensure there is always one respondent.  This isnt completely legit
                    #statistically, but will prevent code from crashing, since always need at least one respondent.
                    #mendelson and elliott (2024) have the number of respondents be drawn from a truncated binomial distribution
                    #trunctated as 1.  If the response probabilities and number of sampled cases are high enough, this
                    #restriction shouldn't make a difference

                    domain_indicator_fixed[p][v,0, :,:] = 1
                    
    #now get the initial guess for the number of cases used to assign the buget
    n_init= n_sampled_cases_for_budget[:-1]
  

    #if this parameter is set to true, start far away from the optimal solution to
    #test robustness of the algorithm
    if start_far_away_solution==True:
        n_init = [10]*len(n_init)

    # Define local optimizer settings
    minimizer_kwargs = {
        "method": "L-BFGS-B",
        "options": {"eps": 0.001}
    }

        
    
    stepsize = sum(n_sampled_cases_for_budget)*perturb_val_basinhopping
    
     


    
    
    # Run basin-hopping with callback
    solution = basinhopping(
        objective_function_main,  
        x0=n_init,  
        minimizer_kwargs=minimizer_kwargs,  
        niter=n_iter_basinhopping,  
        T=0,  
        stepsize=stepsize,  
        callback=callback  # <-- Callback function
    )
    
    #save convergence info to report
    message = solution.message

    function_value= solution.fun
    
    #the solution if length n_strata-1.  Do a few additional calcuations to get a vector of length n_strata
    optimal_strata_n = solution.x
    optimal_strata_n = optimal_strata_n.flatten().tolist()
    n_last_stratum = get_size_last_stratum(n_vec_short=optimal_strata_n,
           total_vc_budget_baseline_in=total_vc_budget_baseline,
           total_vc_budget_topical_in=total_vc_budget_topical,
           n_strata_in=n_strata,
           n_topical_in=n_topical,
           interest_rate_in= interest_rate,
           n_t_in = n_t,
           response_rate_baseline_in=response_rate_baseline,
           response_rate_topical_in=response_rate_topical,
           cost_per_respondent_baseline_in=cost_per_respondent_baseline,
           cost_per_nonrespondent_baseline_in=cost_per_nonrespondent_baseline,
           cost_per_inelig_in=cost_per_inelig,
           inelig_rate_in = inelig_rate,
           cost_per_respondent_topical_in= cost_per_respondent_topical,
           cost_per_nonrespondent_topical_in= cost_per_nonrespondent_topical,
           inital_sample_for_replenishment_in = inital_sample_for_replenishment  )  
    
    optimal_strata_n.append(n_last_stratum)
    
    #get the percent for the dictionary I will return
    denominator = sum(optimal_strata_n)
    optimal_strata_pct = [x / denominator for x in optimal_strata_n]
    
    #also get the variance of the mean for each variable
    mean_se_out=[0.0]*n_topical
    for p in range(0,n_topical):
        mean_se_out[p]=[0.0]*n_vars[p]
        for v in range(0,n_vars[p]):
             mean_se_out[p][v] = get_variance_var_v(p_in=p, v_in=v,n_sampled_in=optimal_strata_n)
    
    #now get the weighted adjusted variance for the initial guess
    #first construct the mean of a variable (so not strata-specific) for normalizing
    mean_overall=[0.0]*n_topical
    for p in range(0,n_topical):
        #get the overall mean across strata, used for normalizing and getting the relative variance
        mean_overall[p]=[None]*n_vars[p]
        for v in range(0,n_vars[p]):
            mean_overall[p][v]=sum(a * b for a, b in zip(mean_param[p][v], strata_size_elig))
    
    sum_variance_optimal = 0.0
    for p in range(0,n_topical):
        for v in range(0,n_vars[p]):
            sum_variance_optimal = sum_variance_optimal + importance_weight[p][v]* mean_se_out[p][v] /(mean_overall[p][v]**2)


                
    #get mean se from the initial guess, to see the improvement        
    mean_se_initial=[0.0]*n_topical
    for p in range(0,n_topical):
        mean_se_initial[p]=[0.0]*n_vars[p]
        for v in range(0,n_vars[p]):
             mean_se_initial[p][v] = get_variance_var_v(p_in=p, v_in=v,n_sampled_in=n_sampled_cases_for_budget)
                
    sum_variance_initial = 0.0
    for p in range(0,n_topical):
        for v in range(0,n_vars[p]):
            sum_variance_initial = sum_variance_initial + importance_weight[p][v]* mean_se_initial[p][v] /(mean_overall[p][v]**2)


    mean_se_pct_improved = (sum_variance_optimal - sum_variance_initial ) / sum_variance_initial
                    
    #this is the objective function for figuring out how much the new sampling rates reduce cost by
    #input is the z in the logit function e(z)/(1+e(z))
    def objective_function_cost_savings(logit_val_in):
  

        if isinstance(logit_val_in,np.ndarray):
            logit_val = logit_val_in.item()
        else:
            logit_val = logit_val_in
        
        sample_pct_change = expit(logit_val)
        n_vec_in_long = [x*sample_pct_change for x in optimal_strata_n]
        sum_variance_out = 0.0
  
        for p in range(0,n_topical):
            #get the overall mean across strata, used for normalizing and getting the relative variance
            mean_overall=[None]*n_vars[p]
            for v in range(0,n_vars[p]):
                mean_overall[v]=sum(a * b for a, b in zip(mean_param[p][v], strata_size_elig))

            for v in range(0,n_vars[p]):

                variance_var_v_unadj =get_variance_var_v(p_in=p,v_in=v, n_sampled_in=n_vec_in_long)


                #now divide by mean squared to get relative variance.  Also multiply 
                #by the importance weight
                sum_variance_out = sum_variance_out + importance_weight[p][v]*variance_var_v_unadj /(mean_overall[v]**2)

        #now get squared deviation between current calculated variance and variance of initial guess
        #since I want to find value where these are equal
        square_deviation = (sum_variance_initial-sum_variance_out)**2
        return square_deviation*obj_scale_value 

    #for initial value, start at 3 which is approximately a probability of .95, so a 5% reduction in sample size
    solution_cost_savings = minimize(objective_function_cost_savings,   3.0 ,  
                        method=optimization_method,options={"eps":0.0001})
    
    pct_reduce_sample = expit(solution_cost_savings.x).item()
    
    
    
    equivalent_n = [x*pct_reduce_sample for x in optimal_strata_n]
    
    
    #now get budget from the equivalent n
    equivalent_budget_baseline,equivalent_budget_topical = gen_budget(
                            n_sampled_in=equivalent_n,
                            n_topical_in=n_topical,
                            interest_rate_in=interest_rate,
                            n_t_in=n_t,
                            response_rate_baseline_in=response_rate_baseline,
                            response_rate_topical_in=response_rate_topical,
                            cost_per_respondent_baseline_in=cost_per_respondent_baseline, 
                            cost_per_nonrespondent_baseline_in=cost_per_nonrespondent_baseline,
                            cost_per_inelig_in=cost_per_inelig,
                            inelig_rate_in=inelig_rate,
                            cost_per_respondent_topical_in=cost_per_respondent_topical, 
                            cost_per_nonrespondent_topical_in=cost_per_nonrespondent_topical,
                            inital_sample_for_replenishment_in= inital_sample_for_replenishment,
                            division_baseline_vs_topical_cost=.75
                            )
    
    pct_reduce_budget = (equivalent_budget_baseline - total_vc_budget_baseline)/ total_vc_budget_baseline


    #get expected number of respondents
    n_respondents_expected=[0.0]*n_topical
    for p in range(0,n_topical):
        for h in range(0,n_strata):
            n_respondents_expected[p] = n_respondents_expected[p] + optimal_strata_n[h]*(1-inelig_rate[h])*response_rate_baseline[h]*response_rate_topical[p][h]
   
            if inital_sample_for_replenishment is not None:
                n_respondents_expected[p] = n_respondents_expected[p] + inital_sample_for_replenishment[h]*response_rate_topical[p][h]                           
            
                                                        
    #get expected number of respondents in domains for variable with domains
    n_domain_expected=[None]*n_topical
    for p in range(0,n_topical):
        n_domain_expected[p] =[0.0]*n_vars[p]
        for v in range(0,n_vars[p]):
            if domain_var[p][v]==True:
                n_domain_expected[p][v]=0.0
                for h in range(0,n_strata):
            
                    
                    n_domain_expected[p][v] = n_domain_expected[p][v] +  optimal_strata_n[h]*(1-inelig_rate[h])*response_rate_baseline[h]*response_rate_topical[p][h]*domain_freq_param[p][v][h]
                    
                    if inital_sample_for_replenishment is not None:
                        n_domain_expected[p][v] = n_domain_expected[p][v] + response_rate_topical[p][h]*domain_freq_param[p][v][h]
                
    return_dict = {
        'optimal_strata_n': optimal_strata_n,
        'optimal_strata_pct': optimal_strata_pct,
        'mean_se':  mean_se_out,
        'mean_se_pct_improved':  mean_se_pct_improved,
        'n_respondents_expected': n_respondents_expected,
        'n_domain_expected':  n_domain_expected,
        'optimization_message' : message,
        'function_value': function_value,
        'pct_reduce_budget' : pct_reduce_budget
    }
    return return_dict

