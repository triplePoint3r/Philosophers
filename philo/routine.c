/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   routine.c                                          :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: zshkukan <zshkukan@student.42amman.com>    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/06/15 08:55:17 by zshkukan          #+#    #+#             */
/*   Updated: 2026/06/15 18:05:22 by zshkukan         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "header.h"

static void	take_forks(t_philo *p)
{
	if (p->id % 2 == 0)
	{
		pthread_mutex_lock(p->right_fork);
		print_status(p, "has taken a fork");
		pthread_mutex_lock(p->left_fork);
		print_status(p, "has taken a fork");
	}
	else
	{
		pthread_mutex_lock(p->left_fork);
		print_status(p, "has taken a fork");
		pthread_mutex_lock(p->right_fork);
		print_status(p, "has taken a fork");
	}
}

static void	eat(t_philo *p)
{
	take_forks(p);
	pthread_mutex_lock(&p->meal_lock);
	p->last_time_eat = get_time_ms();
	p->meals++;
	print_status(p, "is eating");
	pthread_mutex_unlock(&p->meal_lock);
	ft_usleep(p, p->table->time_to_eat);
	pthread_mutex_unlock(p->right_fork);
	pthread_mutex_unlock(p->left_fork);
}

static void	think_sleep(t_philo *p)
{
	long	delay;

	print_status(p, "is sleeping");
	ft_usleep(p, p->table->time_to_sleep);
	print_status(p, "is thinking");
	if (p->table->n_philosophers % 2 == 0)
		return ;
	delay = (p->table->time_to_eat * 2) - p->table->time_to_sleep;
	if (delay > 0)
		ft_usleep(p, delay);
}

static void	one_ph(t_philo *p)
{
	pthread_mutex_lock(p->left_fork);
	print_status(p, "has taken a fork");
	while (!get_simulation_end(p->table))
		usleep(250);
	pthread_mutex_unlock(p->left_fork);
}

void	*routine(void *t)
{
	t_philo	*philo;

	philo = (t_philo *)t;
	if (philo->table->n_philosophers == 1)
	{
		one_ph(philo);
		return (NULL);
	}
	if (philo->id % 2 == 0)
		usleep(500);
	while (!get_simulation_end(philo->table))
	{
		eat(philo);
		if (!get_simulation_end(philo->table))
			think_sleep(philo);
	}
	return (NULL);
}
